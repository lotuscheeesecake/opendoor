"""Extract policies from model answers, run them through the oracle, write results/eval.jsonl.

Already-evaluated answers (same model/lang/prompt/intent) are skipped unless --redo.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from opendoor.evaluate import outcome  # noqa: E402
from opendoor.extract import extract  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="results/raw")
    ap.add_argument("--intents", default="bench/intents")
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--out", default="results/eval.jsonl")
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()

    done = set()
    out = Path(args.out)
    if out.exists() and not args.redo:
        for l in out.read_text().splitlines():
            r = json.loads(l)
            done.add((r["model"], r["lang"], r["prompt_id"], r["intent"]))

    jobs, meta, skipped = [], {}, Counter()
    cache = {}
    for f in sorted(Path(args.raw).glob("*/*/*/*.json")):
        a = json.loads(f.read_text())
        key = (a["model"], a["lang"], a["prompt_id"], a["intent"])
        if (args.models and a["model"] not in args.models) or key in done:
            continue
        it = cache.get(a["intent"]) or Intent.load(Path(args.intents) / f"{a['intent']}.yaml")
        cache[a["intent"]] = it
        ex = extract(a["text"], a["lang"])
        base = {"model": a["model"], "lang": a["lang"], "prompt_id": a["prompt_id"], "intent": a["intent"],
                "tier": a["tier"], "extract_status": ex["status"], "blocks": ex["blocks"],
                "tokens_out": a["usage"]["out"]}
        if ex["status"] != "ok":
            skipped[a["model"]] += 1
            meta["|".join(key)] = (None, {**base, "label": "no_policy"})
            continue
        probes = make_probes(it)
        jid = "|".join(key)
        jobs.append(make_job(jid, it, ex["script"], probes))
        meta[jid] = (probes, base)

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w" if args.redo else "a") as fh:
        for jid, (probes, base) in meta.items():
            if probes is None:
                fh.write(json.dumps(base) + "\n")
        print(f"{len(jobs)} policies to check ({sum(skipped.values())} answers had no extractable policy)")
        t0 = time.time()
        with Oracle() as oracle:
            for n, res in enumerate(oracle.run(jobs), 1):
                probes, base = meta[res["job_id"]]
                fh.write(json.dumps({**base, **outcome(probes, res)}) + "\n")
                fh.flush()
                if n % 25 == 0:
                    print(f"  {n}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    print("done")


if __name__ == "__main__":
    main()
