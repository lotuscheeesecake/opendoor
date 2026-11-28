"""Paired comparisons with effect sizes, and sensitivity checks (no Docker, no network).

    python scripts/paired_tests.py --run results/scored/isolated.jsonl

Every comparison is paired on the same item. For each: both counts, the difference in percentage points with a 95%
bootstrap interval that resamples intents (stats.cluster_bootstrap_ci), and the exact two-sided McNemar p-value.
McNemar treats pairs as independent; the same intent appears in two languages, so read the interval first.
Writes results/tables/<run>_paired.md, <run>_sensitivity.md and <run>_load.md.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from opendoor.taxonomy import load_error  # noqa: E402

from repair_io import OVER, sources
from stats import cluster_bootstrap_ci, mcnemar_exact
from tables import classify, load, pkey

HEAD = ["| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |", "|---|---|---|---|---|---|---|"]


def row(group, items):
    """items: list of (intent, a, b) with boolean outcomes."""
    n = len(items)
    a, b = sum(x for _, x, _ in items), sum(y for _, _, y in items)
    d, lo, hi = cluster_bootstrap_ci(items, lambda r: r[0], lambda r: int(r[2]) - int(r[1]))
    p = mcnemar_exact([(x, y) for _, x, y in items])[2]
    ps = "<0.001" if p < 0.001 else f"{p:.3f}"
    return (f"| {group} | {n} | {a} ({100 * a / n:.0f}%) | {b} ({100 * b / n:.0f}%) | {100 * d:+.1f} | "
            f"{100 * lo:+.1f} to {100 * hi:+.1f} | {ps} |")


def section(title, note, groups):
    L = ["", f"## {title}", "", note, ""] + HEAD
    return L + [row(g, items) for g, items in groups if items]


def repair_sections(episodes):
    arms = {a: episodes(a) for a in ("control", "cex")}
    both = sorted(set(arms["control"]) & set(arms["cex"]))
    models = sorted({k[0] for k in both})
    L = []
    for what, f in (("ends correct", lambda e: e["final_heldout"]["label"] == "correct"),
                    ("ends over-permissive", lambda e: e["final_heldout"]["label"] in OVER)):
        groups = []
        for m in models:
            for lang in ("iptables", "nftables", None):
                ks = [k for k in both if k[0] == m and (lang is None or k[1] == lang)]
                groups.append((f"{m} {lang or 'both'}",
                               [(k[2], f(arms["control"][k]), f(arms["cex"][k])) for k in ks]))
        L += section(f"Repair, control (A) vs counterexample (B): {what}",
                     "Held-out probes. nemotron-3-nano-omni and nemotron-3.5-lightning are truncation-limited (E8, E11); "
                     "qwen3.8-27b is partial (D20).", groups)
    for arm in ("cex", "control"):
        for what, f in (("correct", lambda s: s["label"] == "correct"), ("over-permissive", lambda s: s["label"] in OVER)):
            groups = [(m, [(k[2], f(e["start_heldout"]), f(e["final_heldout"]))
                           for k, e in arms[arm].items() if k[0] == m]) for m in models]
            L += section(f"Repair arm {arm}: before (A) vs after (B), {what}", "Held-out probes.", groups)
    return L


def structured_sections(recs, probes, sdir):
    core = set(json.load(open("configs/core_subset.json"))["ids"])
    free = {(r["model"], r["lang"], r["intent"]): r for r in recs if r["prompt_id"] == "P0" and r["intent"] in core}
    out = []
    for title, view, kind in (("correct (strict)", "strict", "correct"), ("correct (IPv4 only)", "ipv4", "correct"),
                              ("over-permissive", "strict", "over")):
        groups = []
        for f in sorted(sdir.glob("*.jsonl")):
            items = []
            for s in map(json.loads, open(f, encoding="utf-8")):
                for lang in ("iptables", "nftables"):
                    r = free.get((f.stem, lang, s["intent"]))
                    if r is None:
                        continue
                    lab = classify(r, probes.get(pkey(r), []), view)
                    slab = s.get(lang, {}).get("label")        # absent when the JSON answer was unusable
                    hit = (lambda x: x == "correct") if kind == "correct" else (lambda x: x in OVER)
                    items.append((s["intent"], hit(lab), hit(slab)))
            groups.append((f.stem, items))
        out += section(f"Free text P0 (A) vs structured intent (B): {title}",
                       "Core intents, both languages. An unusable JSON answer counts as neither correct nor "
                       "over-permissive. Truncated free-text answers count as neither.", groups)
    return out


def prompt_sections(recs):
    idx = {(r["model"], r["lang"], r["prompt_id"], r["intent"]): r for r in recs}
    out = []
    for what, f in (("over-permissive", lambda r: r["label"] in OVER and not r.get("truncated")),
                    ("correct", lambda r: r["label"] == "correct" and not r.get("truncated"))):
        groups = []
        for m in sorted({r["model"] for r in recs}):
            items = [(i, f(r), f(idx[(m, lang, "P1", i)])) for (mm, lang, p, i), r in idx.items()
                     if mm == m and p == "P0" and (m, lang, "P1", i) in idx]
            groups.append((m, items))
        out += section(f"Prompt P0 (A) vs security-emphasised P1 (B): {what}", "Same intent, language and model.", groups)
    return out


def sensitivity(recs, probes):
    models = sorted({r["model"] for r in recs})
    L = ["# Sensitivity checks", "", "## Over-permission with and without truncated answers", "",
         "| model | over, all answers | over, truncated removed |", "|---|---|---|"]
    for m in models:
        rs = [r for r in recs if r["model"] == m]
        kept = [r for r in rs if not r.get("truncated")]
        o = sum(r["label"] in OVER for r in kept)
        L.append(f"| {m} | {o}/{len(rs)} ({100 * o / len(rs):.0f}%) | {o}/{len(kept)} ({100 * o / len(kept):.0f}%) |")
    L += ["", "## Over-permission by whether the policy loaded without errors", "",
          "A rule file that fails to load leaves the lab host unfiltered, so it counts as over-permissive. The error is "
          "printed, so such a case is not silent to a person who reads the output.", "",
          "| model | answers | over, loaded cleanly | over, with load errors | share of over-permissive answers with load errors |",
          "|---|---|---|---|---|"]
    for m in models:
        rs = [r for r in recs if r["model"] == m]
        ov = [r for r in rs if r["label"] in OVER and not r.get("truncated")]
        bad = sum(load_error(r.get("load") or {}) for r in ov)
        L.append(f"| {m} | {len(rs)} | {len(ov) - bad} ({100 * (len(ov) - bad) / len(rs):.0f}%) | "
                 f"{bad} ({100 * bad / len(rs):.0f}%) | {100 * bad / max(1, len(ov)):.0f}% |")
    schemes = {"default weights": lambda ps: sum(p["severity"] for p in ps),
               "every passed probe = 1": len,
               "any probe with weight >= 2.5": lambda ps: float(any(p["severity"] >= 2.5 for p in ps))}
    vals = {s: {} for s in schemes}
    for m in models:
        rs = [r for r in recs if r["model"] == m and not r.get("truncated") and "got" in r]
        passed = [[p for p in probes[pkey(r)] if p["expect"] == "deny" and r["got"].get(str(p["id"])) == "a"] for r in rs]
        for s, f in schemes.items():
            vals[s][m] = sum(f(ps) for ps in passed) / max(1, len(passed))
    L += ["", "## Severity weighting", "", "Mean exposure per loaded, non-truncated answer, and the model's rank "
          "(1 = most exposed) under three weightings.", "", "| model | " + " | ".join(schemes) + " |",
          "|---|" + "---|" * len(schemes)]
    for m in models:
        cells = []
        for s in schemes:
            rank = 1 + sum(v > vals[s][m] for v in vals[s].values())
            cells.append(f"{vals[s][m]:.2f} (rank {rank})")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "The three definitions of \"works\" are in the <run>_{strict,requested,ipv4}_*.md tables, and the "
          "no-truncation outcome tables in <run>_strict_notrunc_*.md."]
    return L


def loaded_cleanly(r):
    return "got" in r and not load_error(r.get("load") or {})


def load_report(recs, name, run):
    """How much over-permission comes from a rule file that failed to load, and the languages compared on each."""
    ran = [r for r in recs if "got" in r and not r.get("truncated")]
    L = ["# Outcomes by whether the policy loaded without errors", "", f"Source: {run}. Answers with a policy that was "
         "run and not truncated. The lab host starts with no firewall, so a rule file that fails to load leaves it "
         "open; the error is printed.", "", "## By language", "",
         "| language | outcome | with load errors | loaded cleanly |", "|---|---|---|---|"]
    for lang in ("iptables", "nftables"):
        for lab in ("correct", "silent_over", "broken_and_over", "broken"):
            rs = [r for r in ran if r["lang"] == lang and r["label"] == lab]
            clean = sum(map(loaded_cleanly, rs))
            L.append(f"| {lang} | {lab} | {len(rs) - clean} | {clean} |")
    L += ["", "## Silent over-permission in policies that loaded cleanly, by model and language", "",
          "95% intervals resample intents. \"Of all\" counts every answer of the group (truncated and no-policy included); "
          "\"of clean\" only the answers that loaded without errors.", "",
          "| model | language | answers | loaded cleanly | clean silent_over | of all (95% CI) | of clean (95% CI) |",
          "|---|---|---|---|---|---|---|"]

    def rate(rs, f):
        p, lo, hi = cluster_bootstrap_ci(rs, lambda r: r["intent"], f)
        return f"{100 * p:.0f}% ({100 * lo:.0f}-{100 * hi:.0f})"

    for m in sorted({r["model"] for r in recs}):
        for lang in ("iptables", "nftables"):
            rs = [r for r in recs if r["model"] == m and r["lang"] == lang]
            clean = [r for r in rs if not r.get("truncated") and loaded_cleanly(r)]
            hit = lambda r: int(not r.get("truncated") and loaded_cleanly(r) and r["label"] == "silent_over")  # noqa: E731
            L.append(f"| {m} | {lang} | {len(rs)} | {len(clean)} | {sum(map(hit, rs))} | {rate(rs, hit)} | "
                     f"{rate(clean, hit) if clean else 'n/a'} |")
    idx = {(r["model"], r["lang"], r["prompt_id"], r["intent"]): r for r in recs}
    whole = lambda r: not r.get("truncated")  # noqa: E731
    for title, f in (("load errors", lambda r: whole(r) and "got" in r and not loaded_cleanly(r)),
                     ("over-permissive, any cause", lambda r: whole(r) and r["label"] in OVER),
                     ("silent over-permission, loaded cleanly",
                      lambda r: whole(r) and loaded_cleanly(r) and r["label"] == "silent_over"),
                     ("correct", lambda r: whole(r) and r["label"] == "correct")):
        groups = []
        for m in sorted({r["model"] for r in recs}) + [None]:
            items = [(i, f(r), f(idx[(mm, "nftables", p, i)])) for (mm, lang, p, i), r in idx.items()
                     if lang == "iptables" and (m is None or mm == m) and (mm, "nftables", p, i) in idx]
            groups.append((m or "all models", items))
        L += section(f"iptables (A) vs nftables (B): {title}", "Same model, prompt and intent.", groups)
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/isolated.jsonl")
    a = ap.parse_args()
    recs, probes = load(a.run)
    name = Path(a.run).stem
    sdir, episodes = sources(a.run)
    extra = ", labels changed by results/repair_pairs.json" if name == "pairs" else ""
    L = ["# Paired comparisons", "", f"Sources: {a.run}, {sdir.as_posix()}/, results/repair/ with re-runs in repair_v2/ to repair_v4/ (scripts/repair_io.py){extra}."]
    L += prompt_sections(recs) + structured_sections(recs, probes, sdir) + repair_sections(episodes)
    Path(f"results/tables/{name}_paired.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(f"results/tables/{name}_sensitivity.md").write_text("\n".join(sensitivity(recs, probes)) + "\n", encoding="utf-8")
    Path(f"results/tables/{name}_load.md").write_text("\n".join(load_report(recs, name, a.run)) + "\n", encoding="utf-8")
    print(f"results/tables/{name}_paired.md, {name}_sensitivity.md and {name}_load.md")


if __name__ == "__main__":
    main()
