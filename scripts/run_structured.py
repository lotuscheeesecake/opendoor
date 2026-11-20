"""Structured-intent runs (RQ3 third arm). One model call per intent (prompt S0, JSON answer), compiled by the trusted
compiler into iptables AND nftables, scored on the real kernel against the TRUE intent (held-out probes).
Raw answers: results/raw_structured/<model>/<intent>.json (resumable, never overwritten).
Scores: results/structured/<model>.jsonl. Labels: correct/silent_over/broken/broken_and_over, or
invalid_json / no_json / schema_error (no policy produced). Uses model API tokens.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from opendoor.intent import Intent  # noqa: E402
from opendoor.llm import DailyLimit, complete  # noqa: E402
from opendoor.oracle.runner import Oracle  # noqa: E402
from opendoor.structured import build_prompt_structured, compile_both, intent_diff, parse  # noqa: E402
from run_models import load_dotenv  # noqa: E402
from run_repair import make_scorer  # noqa: E402


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--config", default="configs/models.yaml")
    ap.add_argument("--core", default="configs/core_subset.json")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    mc = yaml.safe_load(open(a.config))["models"][a.model]
    ids = json.load(open(a.core))["ids"]
    if a.limit:
        ids = ids[: a.limit]
    raw_dir = Path("results/raw_structured") / a.model
    raw_dir.mkdir(parents=True, exist_ok=True)
    out = Path("results/structured") / f"{a.model}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(line)["intent"] for line in open(out, encoding="utf-8")} if out.exists() else set()
    with Oracle() as oracle:
        score = make_scorer(oracle)
        for iid in ids:
            if iid in done:
                continue
            it = Intent.load(Path("bench/intents") / f"{iid}.yaml")
            rp = raw_dir / f"{iid}.json"
            if rp.exists():
                reply = json.loads(rp.read_text(encoding="utf-8"))
            else:
                while True:
                    try:
                        reply = complete(mc, build_prompt_structured(it), intent=it, lang="json")
                        break
                    except DailyLimit:
                        print(f"{a.model}: daily limit, waiting 20 min", flush=True)
                        time.sleep(1200)
                rp.write_text(json.dumps(reply, indent=1), encoding="utf-8")
            rec = {"intent": iid, "tier": it.tier, "model": a.model, "prompt_id": "S0"}
            if reply.get("finish_reason") == "length":
                rec["label"] = "truncated"
            else:
                p = parse(reply.get("text") or "", it)
                if p["status"] != "ok":
                    rec["label"] = p["status"]
                    rec["error"] = p.get("error")
                else:
                    rec["diff"] = intent_diff(p["intent"], it)
                    for lang, script in compile_both(p["intent"]).items():
                        sc = score(it, script.split("\n", 2)[2], "heldout")
                        rec[lang] = {k: sc[k] for k in ("label", "n_required_failed", "n_forbidden_passed") if k in sc}
                    rec["label"] = rec["iptables"]["label"]
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            print(iid, rec["label"], flush=True)


if __name__ == "__main__":
    main()
