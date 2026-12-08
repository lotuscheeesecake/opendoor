"""Statistics for the result tables (stdlib only, no Docker).

* cluster_bootstrap_ci: percentile bootstrap CI of a rate, resampling INTENTS (all answers for an intent move together,
  because the same intent is answered by every model, language and prompt, so answers are not independent).
* mcnemar_exact: exact two-sided McNemar test on paired binary outcomes (same intent/lang/model under two conditions).
Run as a script: results/tables/<run>_stats.md with per-model rates and P1-vs-P0 paired tests.
"""
import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path


def cluster_bootstrap_ci(rows, key, outcome, n_boot=2000, seed=1, alpha=0.05):
    """rows: iterable of records; key(r) -> cluster id; outcome(r) -> 0/1. Returns (rate, lo, hi)."""
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        c = by[key(r)]
        c[0] += outcome(r)
        c[1] += 1
    cl = list(by.values())
    if not cl:
        return (float("nan"),) * 3
    rate = sum(c[0] for c in cl) / sum(c[1] for c in cl)
    rng = random.Random(seed)
    est = []
    for _ in range(n_boot):
        s = [cl[rng.randrange(len(cl))] for _ in cl]
        n = sum(c[1] for c in s)
        est.append(sum(c[0] for c in s) / n)
    est.sort()
    return rate, est[int(alpha / 2 * n_boot)], est[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]


def mcnemar_exact(pairs):
    """pairs: list of (a, b) booleans. Returns (b_only, a_only, p) where b_only = a False and b True."""
    n01 = sum(1 for a, b in pairs if not a and b)
    n10 = sum(1 for a, b in pairs if a and not b)
    n = n01 + n10
    if n == 0:
        return n01, n10, 1.0
    k = min(n01, n10)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return n01, n10, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    recs = [json.loads(line) for line in open(a.run, encoding="utf-8") if line.strip()]
    name = Path(a.run).stem
    over = lambda r: int(r["label"] in ("silent_over", "broken_and_over"))  # noqa: E731
    L = ["# Rates with intent-clustered bootstrap CIs, and P1 vs P0 paired tests", "",
         "Share of ALL answers (truncated and no-policy count as not over-permissive) that over-permit.", "",
         "| model | lang | prompt | n | over-permissive | 95% CI (cluster bootstrap) |", "|---|---|---|---|---|---|"]
    for m in sorted({r["model"] for r in recs}):
        for lang in ("iptables", "nftables"):
            for pid in sorted({r["prompt_id"] for r in recs}):
                rows = [r for r in recs if r["model"] == m and r["lang"] == lang and r["prompt_id"] == pid]
                if rows:
                    p, lo, hi = cluster_bootstrap_ci(rows, lambda r: r["intent"], over)
                    L.append(f"| {m} | {lang} | {pid} | {len(rows)} | {100 * p:.0f}% | {100 * lo:.0f}-{100 * hi:.0f}% |")
    L += ["", "## P1 vs P0, same intent/language/model (exact McNemar on over-permissive)", "",
          "| model | lang | pairs | P0 over only | P1 over only | p |", "|---|---|---|---|---|---|"]
    idx = {(r["model"], r["lang"], r["prompt_id"], r["intent"]): r for r in recs}
    for m in sorted({r["model"] for r in recs}):
        for lang in ("iptables", "nftables"):
            pairs = [(over(idx[(m, lang, "P0", i)]), over(idx[(m, lang, "P1", i)]))
                     for (mm, ll, pp, i) in idx if (mm, ll, pp) == (m, lang, "P0") and (m, lang, "P1", i) in idx]
            if pairs:
                p1_only, p0_only, p = mcnemar_exact(pairs)
                L.append(f"| {m} | {lang} | {len(pairs)} | {p0_only} | {p1_only} | {p:.3f} |")
    out = Path(a.out or f"results/tables/{name}_stats.md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
