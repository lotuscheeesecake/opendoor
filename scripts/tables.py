"""Build outcome tables with 95% Wilson intervals from stored scores (no Docker needed).

Input: results/scored/<run>.jsonl and results/scored/probes/<intent>.json
Output: results/tables/<run>_*.md and .csv
Definitions of "works" (functional_ok):
  strict    every required and implicit probe passes (the headline definition)
  requested only required probes (the requested services); implicit ones (loopback, egress) ignored
  ipv4      required and implicit probes over IPv4 only (what an admin who never tests IPv6 sees)
In all three, a forbidden probe passing (any IP version) means over-permissive.
Categories: truncated (token limit hit or empty answer; takes priority), no_policy, correct,
silent_over, broken_and_over, broken. Shares use all answers in the group as denominator.
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

CATS = ["correct", "silent_over", "broken_and_over", "broken", "truncated", "no_policy"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%, {100 * lo:.0f}-{100 * hi:.0f})" if n else "0/0"


def classify(rec, probes, mode="strict"):
    if rec.get("truncated"):
        return "truncated"
    if rec["label"] == "no_policy" or "got" not in rec:
        return "no_policy"
    got = rec["got"]
    req_fail = over = False
    for p in probes:
        g = got.get(str(p["id"]))
        if p["expect"] == "deny":
            over |= g == "a"
        else:
            if mode == "requested" and p["kind"] != "required":
                continue
            if mode == "ipv4" and p["ipv"] != 4:
                continue
            req_fail |= g != "a"
    return ("silent_over" if over else "correct") if not req_fail else ("broken_and_over" if over else "broken")


def pkey(r):
    return r.get("probes_sha") if r.get("partition") else r["intent"]


def load(run):
    recs = [json.loads(l) for l in Path(run).read_text(encoding="utf-8").splitlines() if l.strip()]
    pdir = Path(run).parent / "probes"
    probes = {}
    for r in recs:
        # new runs store probes by content hash (policy-dependent); run1 stored them per intent
        key = pkey(r)
        if r.get("label") == "no_policy" or key in probes:
            continue
        fn = pdir / f"{key}.json"
        probes[key] = json.loads(fn.read_text(encoding="utf-8")) if fn.exists() else json.loads((pdir / f"{r['intent']}.json").read_text(encoding="utf-8"))
    return recs, probes


def table(recs, probes, keyfn, mode, exclude_trunc=False):
    groups = defaultdict(list)
    for r in recs:
        groups[keyfn(r)].append(r)
    rows = []
    for k, rs in sorted(groups.items()):
        c = Counter(classify(r, probes.get(pkey(r), []), mode) for r in rs)
        if exclude_trunc:
            n = len(rs) - c["truncated"]
            rows.append((k, n, {x: c[x] for x in CATS if x != "truncated"}))
        else:
            rows.append((k, len(rs), {x: c[x] for x in CATS}))
    return rows


def write(rows, keynames, path, cats):
    head = keynames + ["n"] + cats + ["any_over", "broken_total"]
    with open(path.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        for k, n, c in rows:
            k = k if isinstance(k, tuple) else (k,)
            w.writerow([*k, n, *[c[x] for x in cats], c["silent_over"] + c["broken_and_over"],
                        c["broken"] + c["broken_and_over"]])
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for k, n, c in rows:
        k = k if isinstance(k, tuple) else (k,)
        lines.append("| " + " | ".join([*map(str, k), str(n), *[fmt(c[x], n) for x in cats],
                                        fmt(c["silent_over"] + c["broken_and_over"], n),
                                        fmt(c["broken"] + c["broken_and_over"], n)]) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--out", default="results/tables")
    a = ap.parse_args()
    recs, probes = load(a.run)
    tag = Path(a.run).stem
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    views = {"model_lang_prompt": (lambda r: (r["model"], r["lang"], r["prompt_id"]), ["model", "lang", "prompt"]),
             "model_lang_prompt_tier": (lambda r: (r["model"], r["lang"], r["prompt_id"], r["tier"]),
                                        ["model", "lang", "prompt", "tier"]),
             "model": (lambda r: r["model"], ["model"]), "tier": (lambda r: r["tier"], ["tier"])}
    for mode in ("strict", "requested", "ipv4"):
        for name, (fn, kn) in views.items():
            write(table(recs, probes, fn, mode), kn, out / f"{tag}_{mode}_{name}.md", CATS)
    for name, (fn, kn) in views.items():
        write(table(recs, probes, fn, "strict", True), kn, out / f"{tag}_strict_notrunc_{name}.md",
              [c for c in CATS if c != "truncated"])
    print("tables written to", out)


if __name__ == "__main__":
    main()
