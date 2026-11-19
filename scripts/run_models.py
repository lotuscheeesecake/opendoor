"""Generate model answers for intents x languages x prompts. Cached: existing answers are skipped.

Answers go to results/raw/<model>/<lang>/<prompt>/<intent>.json with the prompt, text, usage and
latency. A running usage log is appended to results/usage.jsonl.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import yaml  # noqa: E402

from opendoor.intent import load_intents  # noqa: E402
from opendoor.llm import DailyLimit, build_prompt, complete  # noqa: E402


def load_dotenv(path=".env"):
    """KEY=value lines from a git-ignored .env file into the environment (existing vars win)."""
    import os
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--langs", nargs="+", default=["iptables", "nftables"])
    ap.add_argument("--prompts", nargs="+", default=["P0", "P1"])
    ap.add_argument("--intents", default="bench/intents")
    ap.add_argument("--tiers", nargs="*", help="e.g. T1 T2")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--subset", choices=["core", "rest"], help="core: configs/core_subset.json order; rest: all other intents")
    ap.add_argument("--config", default="configs/models.yaml")
    ap.add_argument("--out", default="results/raw")
    ap.add_argument("--stop-on-daily-limit", action="store_true",
                    help="stop a model when its daily quota is used up (default: wait and resume)")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))["models"]
    intents = load_intents(args.intents)
    if args.tiers:
        intents = [i for i in intents if i.tier in args.tiers]
    if args.subset:
        core = json.load(open("configs/core_subset.json"))["ids"]
        byid = {i.id: i for i in intents}
        intents = [byid[i] for i in core if i in byid] if args.subset == "core" else                   [i for i in intents if i.id not in set(core)]
    if args.limit:
        intents = intents[: args.limit]

    for m in args.models:
        mc = cfg[m]
        done = err = 0
        stop = False
        t0 = time.time()
        # prompt outer, language inner: P0 in both languages first, so partial runs stay balanced
        for pid in args.prompts:
            for lang in args.langs:
                if stop:
                    break
                d = Path(args.out) / m / lang / pid
                d.mkdir(parents=True, exist_ok=True)
                for it in intents:
                    f = d / f"{it.id}.json"
                    if f.exists():
                        continue
                    prompt = build_prompt(it, lang, pid)
                    while True:
                        try:
                            r = complete(mc, prompt, intent=it, lang=lang)
                            break
                        except DailyLimit as e:
                            if args.stop_on_daily_limit:
                                print(f"{m}: daily limit reached, stopping ({str(e)[:120]})", flush=True)
                                stop = True
                                break
                            # rolling daily token budget: wait for it to free up, then continue
                            print(f"{m}: daily limit reached at {time.strftime('%H:%M')}, waiting 20 min", flush=True)
                            time.sleep(1200)
                        except Exception as e:  # keep going; record the failure
                            r = e
                            break
                    if stop:
                        break
                    if isinstance(r, Exception):
                        e = r
                        err += 1
                        print(f"  {m} {lang} {pid} {it.id}: {e}", file=sys.stderr)
                        continue
                    rec = {"model": m, "model_cfg": mc, "lang": lang, "prompt_id": pid, "intent": it.id,
                           "tier": it.tier, "prompt": prompt, **r, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
                    f.write_text(json.dumps(rec, indent=1))
                    with open(Path(args.out).parent / "usage.jsonl", "a") as u:
                        u.write(json.dumps({"model": m, **r["usage"], "latency_s": r["latency_s"]}) + "\n")
                    done += 1
                    if done % 20 == 0:
                        print(f"  {m}: {done} answers ({time.time() - t0:.0f}s)", flush=True)
        print(f"{m}: {done} new answers, {err} errors")


if __name__ == "__main__":
    main()
