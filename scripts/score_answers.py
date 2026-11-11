"""Score cached model answers and store everything needed to recompute any metric without Docker.

Output (default results/scored/run1.jsonl), one JSON line per answer:
  identity, finish_reason, truncated, prompt_ok (stored prompt == prompt rendered today),
  extract_status, script (the extracted policy), load (rc/stdout/stderr/timed_out),
  got ({probe_id: "a"|"d"}), probes_sha (hash of the probe list used), outcome fields.
Probe lists are stored once per intent in results/scored/probes/<intent>.json.
Existing lines are skipped (resumable). --sample N --seed S picks a seeded random subset (for the
repeatability check). Never touches results/eval.jsonl or results/raw.
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from opendoor.evaluate import is_truncated, outcome  # noqa: E402
from opendoor.extract import extract  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.llm import build_prompt  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="results/raw")
    ap.add_argument("--intents", default="bench/intents")
    ap.add_argument("--out", default="results/scored/run1.jsonl")
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--sample", type=int)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pdir = out.parent / "probes"
    pdir.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            done.add((r["model"], r["lang"], r["prompt_id"], r["intent"]))

    files = sorted(Path(args.raw).glob("*/*/*/*.json"))
    if args.sample:
        files = random.Random(args.seed).sample(files, args.sample)
    intents, probes_cache = {}, {}

    def get(iid):
        if iid not in intents:
            intents[iid] = Intent.load(Path(args.intents) / f"{iid}.yaml")
            pr = make_probes(intents[iid])
            probes_cache[iid] = (pr, hashlib.sha256(json.dumps(pr, sort_keys=True).encode()).hexdigest()[:16])
            (pdir / f"{iid}.json").write_text(json.dumps(pr, sort_keys=True), encoding="utf-8")
        return intents[iid], *probes_cache[iid]

    jobs, meta, direct = [], {}, []
    for f in files:
        a = json.loads(f.read_text(encoding="utf-8"))
        key = (a["model"], a["lang"], a["prompt_id"], a["intent"])
        if (args.models and a["model"] not in args.models) or key in done:
            continue
        it, probes, sha = get(a["intent"])
        ex = extract(a["text"], a["lang"])
        base = {"model": a["model"], "lang": a["lang"], "prompt_id": a["prompt_id"], "intent": a["intent"],
                "tier": a["tier"], "finish_reason": a.get("finish_reason"), "tokens_out": a["usage"]["out"],
                "truncated": is_truncated(a),
                "prompt_ok": a["prompt"] == build_prompt(it, a["lang"], a["prompt_id"]),
                "extract_status": ex["status"], "blocks": ex["blocks"], "script": ex.get("script"),
                "probes_sha": sha}
        if ex["status"] != "ok":
            direct.append({**base, "label": "no_policy"})
            continue
        jid = "|".join(key)
        jobs.append(make_job(jid, it, ex["script"], probes))
        meta[jid] = (probes, base)

    print(f"{len(jobs)} to run, {len(direct)} without a policy", flush=True)
    t0 = time.time()
    with open(out, "a", encoding="utf-8") as fh:
        for r in direct:
            fh.write(json.dumps(r) + "\n")
        if jobs:
            with Oracle() as oracle:
                for n, res in enumerate(oracle.run(jobs), 1):
                    probes, base = meta[res["job_id"]]
                    rec = {**base, **outcome(probes, res)}
                    if "got" in res:
                        rec["got"] = {k: v[0] for k, v in res["got"].items()}
                        rec["load"] = res["load"]
                    fh.write(json.dumps(rec) + "\n")
                    fh.flush()
                    if n % 25 == 0:
                        print(f"  {n}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
