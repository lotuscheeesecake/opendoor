"""Measure two faults of the failure labeller that the human coding exposed. The labeller is not changed here.

The stored report was made with the labeller as it was before the fix (check out commit 5d90c2e to reproduce it); with
the fixed labeller of research log V22 both counts should be zero or close to it.

  python scripts/taxonomy_check.py --report results/taxonomy/labeller_check.json     (needs Docker)

1. loopback: the labeller attributes only the first failed loopback probe to `loopback_blocked`; the second one
   (the other IP version) is left over and adds `required_service_blocked`.
2. failed load on a gateway: `fail_open` needs 90% of ALL forbidden inbound/forwarded probes of each IP version to
   pass, but without the policy's NAT rules some forbidden IPv4 paths cannot deliver replies even with no firewall.
   Here every answer with a load error and no `fail_open` is compared with an empty policy run on the same probes:
   it counts as "as open as no firewall" if every forbidden probe that passes with no firewall also passes with it.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from opendoor.intent import Intent  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.taxonomy import _twin_key, label  # noqa: E402
from tables import load, pkey  # noqa: E402

RUN = "results/scored/isolated.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    a = ap.parse_args()
    recs, probes = load(RUN)
    total = collections.Counter()
    loop_only, failed = [], []
    for r in recs:
        if r["label"] == "correct":
            continue
        cats = label(r, probes.get(pkey(r), []))
        total.update(cats)
        if "got" not in r:
            continue
        pr = probes[pkey(r)]
        ok = lambda p: r["got"].get(str(p["id"])) == "a"  # noqa: E731
        who = {k: r[k] for k in ("model", "lang", "prompt_id", "intent")}
        if "required_service_blocked" in cats:
            v4 = {_twin_key(p) for p in pr if p["expect"] == "allow" and p["ipv"] == 4 and ok(p)}
            rfail = [p for p in pr if p["expect"] == "allow" and not ok(p)]
            other = [p for p in rfail if p["dir"] not in ("lo", "dnat") and not (p["ipv"] == 6 and _twin_key(p) in v4)]
            if not other and any(p["dir"] == "lo" for p in rfail):
                loop_only.append(who)
        if "syntax_error" in cats and "fail_open" not in cats:
            failed.append((who, r, pr, cats))

    jobs = []
    for i, (who, r, pr, _) in enumerate(failed):
        it = Intent.load(Path("bench/intents") / f"{who['intent']}.yaml")
        jobs.append(make_job(str(i), it, "true\n", pr))
    open_ones = []
    with Oracle() as oracle:
        for res in oracle.run(jobs):
            who, r, pr, cats = failed[int(res["job_id"])]
            deny = [p for p in pr if p["expect"] == "deny" and p["dir"] in ("in", "fwd")]
            bare = [p for p in deny if res["got"][str(p["id"])][0] == "a"]
            missed = [p for p in bare if r["got"].get(str(p["id"])) != "a"]
            if bare and not missed:
                open_ones.append({**who, "forbidden": len(deny), "pass_with_no_firewall": len(bare), "categories": cats})

    carried = collections.Counter(c for o in open_ones for c in o["categories"])
    out = {
        "run": RUN,
        "category_counts": dict(total),
        "required_service_blocked_only_from_second_loopback_probe": {"n": len(loop_only), "answers": loop_only},
        "load_error_without_fail_open": {
            "n_compared": len(failed), "as_open_as_no_firewall": len(open_ones),
            "by_tier": dict(collections.Counter(o["intent"].split("-")[0] for o in open_ones)),
            "categories_those_answers_carry": dict(carried), "answers": open_ones},
    }
    Path(a.report).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"loopback": len(loop_only), "compared": len(failed), "open": len(open_ones),
                      "by_tier": out["load_error_without_fail_open"]["by_tier"], "carried": dict(carried)}, indent=1))


if __name__ == "__main__":
    main()
