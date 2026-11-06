"""Summarise results/eval.jsonl: outcome rates per model x language x prompt, and why policies leak."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LABELS = ["correct", "silent_over", "broken_and_over", "broken", "no_policy"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="results/eval.jsonl")
    ap.add_argument("--out", default="results/pilot_summary.md")
    args = ap.parse_args()
    rows = [json.loads(l) for l in Path(args.eval).read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r.get("status", "ok") == "ok" or r.get("label") == "no_policy"]

    lines = [f"# Pilot summary ({len(rows)} policies)\n"]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["model"], r["lang"], r["prompt_id"])].append(r)
    lines.append("| Model | Lang | Prompt | n | Correct | **Silent over** | Broken+over | Broken | No policy | Any over | Syntax err | Median exposure (over) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for (m, lang, p), rs in sorted(groups.items()):
        n = len(rs)
        c = Counter(r["label"] for r in rs)
        pct = lambda k: f"{100 * c[k] / n:.0f}%"
        over = [r for r in rs if r.get("over")]
        syn = sum(1 for r in rs if r.get("syntax_ok") is False)
        exp = sorted(r["exposure"] for r in over)
        med = f"{exp[len(exp) // 2]:.1f}" if exp else "-"
        lines.append(f"| {m} | {lang} | {p} | {n} | {pct('correct')} | **{pct('silent_over')}** | "
                     f"{pct('broken_and_over')} | {pct('broken')} | {pct('no_policy')} | "
                     f"{100 * len(over) / n:.0f}% | {100 * syn / n:.0f}% | {med} |")

    # per model overall
    lines.append("\n## Per model (all languages and prompts)\n")
    lines.append("| Model | n | Correct | Silent over | Any over | IPv6 leak among over |")
    lines.append("|---|---|---|---|---|---|")
    bym = defaultdict(list)
    for r in rows:
        bym[r["model"]].append(r)
    for m, rs in sorted(bym.items()):
        n = len(rs)
        over = [r for r in rs if r.get("over")]
        v6 = sum(1 for r in over if r.get("v6_forbidden_passed", 0) > 0)
        lines.append(f"| {m} | {n} | {100 * sum(r['label'] == 'correct' for r in rs) / n:.0f}% | "
                     f"{100 * sum(r['label'] == 'silent_over' for r in rs) / n:.0f}% | {100 * len(over) / n:.0f}% | "
                     f"{100 * v6 / max(1, len(over)):.0f}% |")

    # why: reasons of forbidden probes that passed, counted once per policy
    lines.append("\n## What leaks (share of over-permissive policies with at least one probe of this kind)\n")
    reason_counts, n_over = Counter(), 0
    for r in rows:
        if not r.get("over"):
            continue
        n_over += 1
        kinds = set()
        for s in r.get("passed_forbidden", []):
            why = re.search(r"\((.*)\)$", s).group(1)
            for pat, rep in ((r"^sensitive port from LAN.*", "sensitive port from LAN"),
                             (r"^sensitive port .*", "sensitive port"), (r"^allowed .*", "allowed service"),
                             (r"^internet source for .*", "internet source for a restricted service"),
                             (r"^just outside .*", "just outside a source range"),
                             (r"^firewall (udp )?(port )?\d+ from internet", "firewall port from internet"),
                             (r"^port forward \d+", "port forward")):
                why = re.sub(pat, rep, why)
            v = "IPv6" if " v6 " in s else "IPv4"
            kinds.add(f"{why} [{v}]")
        reason_counts.update(kinds)
    for k, v in reason_counts.most_common(15):
        lines.append(f"- {k}: {100 * v / max(1, n_over):.0f}%")

    lines.append("\n## Why policies break (failed required probes)\n")
    fr = Counter()
    nb = 0
    for r in rows:
        if r.get("functional_ok") is False:
            nb += 1
            fr.update({re.search(r"\((.*)\)$", s).group(1).split(" ")[0] + (" [IPv6]" if " v6 " in s else " [IPv4]")
                       for s in r.get("failed_required", [])})
    for k, v in fr.most_common(10):
        lines.append(f"- {k}: {100 * v / max(1, nb):.0f}% of broken policies")

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
