"""Checker test suite: run reference and seeded-bug policies through the oracle.

Every reference policy must come out "correct"; every seeded bug must produce its expected outcome
("over" -> some forbidden probe passes, "func" -> some required probe fails). Exit code 1 if any check
fails. Writes results/checker_suite.jsonl.
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from opendoor.compile import COMPILERS, bug_applies, expected_for  # noqa: E402
from opendoor.evaluate import outcome  # noqa: E402
from opendoor.intent import load_intents  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--intents", default="bench/intents")
    ap.add_argument("--langs", nargs="*", default=["iptables", "nftables"])
    ap.add_argument("--limit", type=int, default=0, help="only the first N intents")
    ap.add_argument("--tiers", nargs="*", help="only these tiers, e.g. T3")
    ap.add_argument("--bugs-per-intent", type=int, default=2)
    ap.add_argument("--no-refs", action="store_true")
    ap.add_argument("--bugs", nargs="*", help="run exactly these seeded bug types for every applicable intent "
                                              "(default: a seeded random choice of --bugs-per-intent)")
    ap.add_argument("--split", default="dev", choices=["dev", "heldout"], help="probe set to use")
    ap.add_argument("--no-partition", action="store_true", help="original policy-independent probes only")
    ap.add_argument("--out", default="results/checker_suite.jsonl")
    args = ap.parse_args()

    intents = load_intents(args.intents)
    if args.tiers:
        intents = [i for i in intents if i.tier in args.tiers]
    if args.limit:
        intents = intents[: args.limit]
    rng = random.Random(7)
    jobs, meta = [], {}
    for it in intents:
        bugs = [b for b in expected_for(it) if bug_applies(it, b)]
        chosen = [b for b in args.bugs if b in bugs] if args.bugs else rng.sample(bugs, min(args.bugs_per_intent, len(bugs)))
        for lang in args.langs:
            variants = ([] if args.no_refs else [None]) + chosen
            for bug in variants:
                jid = f"{it.id}|{lang}|{bug or 'ref'}"
                script = COMPILERS[lang](it, {bug} if bug else frozenset())
                probes = make_probes(it, None if args.no_partition else script, args.split)
                jobs.append(make_job(jid, it, script, probes))
                meta[jid] = (probes, bug, expected_for(it))

    print(f"{len(jobs)} jobs ({len(intents)} intents x {args.langs})")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fails, n, t0 = [], 0, time.time()
    with Oracle() as oracle, open(args.out, "w") as fh:
        for res in oracle.run(jobs):
            probes, bug, expmap = meta[res["job_id"]]
            o = outcome(probes, res)
            n += 1
            base = [q for q in probes if not q["reason"].startswith("partition")]
            o_old = outcome(base, res)   # what the original (policy-independent) probes alone would say
            def meets(o):
                if o["status"] != "ok":
                    return False
                if bug is None:
                    return o["label"] == "correct" and o["syntax_ok"]
                exp = expmap[bug]
                return (("over" not in exp) or o["over"]) and (("func" not in exp) or not o["functional_ok"])
            ok = meets(o)
            ok_old = meets(o_old)
            n_part = sum(1 for q in probes if q["reason"].startswith("partition"))
            if not ok:
                fails.append((res["job_id"], o))
            fh.write(json.dumps({"job_id": res["job_id"], "bug": bug, "pass": ok, "pass_base_probes_only": ok_old,
                                 "n_probes": len(probes), "n_partition": n_part, **o,
                                 "elapsed_s": res.get("elapsed_s")}) + "\n")
            if n % 25 == 0:
                print(f"  {n}/{len(jobs)}  failures so far: {len(fails)}  ({time.time() - t0:.0f}s)", flush=True)

    print(f"\n{n - len(fails)}/{n} checks passed in {time.time() - t0:.0f}s")
    for jid, o in fails[:15]:
        print(f"FAIL {jid}: {o.get('label', o.get('error'))}")
        for k in ("failed_required", "passed_forbidden"):
            for s in o.get(k, [])[:4]:
                print(f"     {k}: {s}")
        if o.get("load_stderr"):
            print(f"     stderr: {o['load_stderr'][:200]}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
