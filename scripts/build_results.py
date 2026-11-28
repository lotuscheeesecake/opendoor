"""One command rebuilds every table and figure from stored scores (no Docker, no network, no model calls).

    python scripts/build_results.py --run results/scored/isolated.jsonl    # sampled probes; includes failure categories
    python scripts/build_results.py --run results/scored/pairs.jsonl       # outcomes with the source-and-port check added

Steps: outcome tables (tables.py), failure labels and taxonomy tables (label_failures.py), clustered bootstrap and
McNemar tables (stats.py), repair summary (results/repair/), structured-intent summary (results/structured/),
and SVG figures in results/figures/ (written by hand, no plotting library needed).
Every number in the paper must come from a file this script writes.
"""
import argparse
import csv
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from repair_io import sources

PY = sys.executable
COLORS = {"correct": "#2e7d32", "silent_over": "#c62828", "broken_and_over": "#6a1b9a", "broken": "#ef6c00",
          "truncated": "#9e9e9e", "no_policy": "#bdbdbd"}


def run(*cmd):
    print(">", " ".join(cmd), flush=True)
    subprocess.run([PY, "-X", "utf8", *cmd], check=True)


def stacked_bars_svg(rows, cats, path, title):
    """rows: [(label, {cat: count}, n)]; horizontal stacked bars of shares."""
    w, left, bar_h, gap, top = 900, 330, 22, 10, 50
    h = top + len(rows) * (bar_h + gap) + 60
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif" font-size="12">',
         f'<text x="10" y="22" font-size="15" font-weight="bold">{title}</text>']
    for i, (lab, c, n) in enumerate(rows):
        y = top + i * (bar_h + gap)
        s.append(f'<text x="{left - 8}" y="{y + 15}" text-anchor="end">{lab} (n={n})</text>')
        x = left
        for cat in cats:
            v = c.get(cat, 0)
            if v:
                wd = (w - left - 20) * v / n
                s.append(f'<rect x="{x:.1f}" y="{y}" width="{wd:.1f}" height="{bar_h}" fill="{COLORS[cat]}"><title>{cat}: {v}/{n}</title></rect>')
                x += wd
    ly = top + len(rows) * (bar_h + gap) + 15
    x = left
    for cat in cats:
        s.append(f'<rect x="{x}" y="{ly}" width="12" height="12" fill="{COLORS[cat]}"/><text x="{x + 16}" y="{ly + 11}">{cat}</text>')
        x += 110
    s.append("</svg>")
    path.write_text("\n".join(s), encoding="utf-8")


def outcome_figure(tag, fig_dir):
    f = Path("results/tables") / f"{tag}_strict_model_lang_prompt.csv"
    cats = ["correct", "silent_over", "broken_and_over", "broken", "truncated", "no_policy"]
    rows = []
    for r in csv.DictReader(open(f, encoding="utf-8")):
        rows.append((f"{r['model']} {r['lang']} {r['prompt']}", {c: int(r[c]) for c in cats}, int(r["n"])))
    stacked_bars_svg(rows, cats, fig_dir / f"{tag}_outcomes.svg", "Outcome of each answer (strict), by model, language, prompt")


def repair_summary(out_md, episodes, note):
    L = ["# Repair summary (held-out probes)", "",
         "Source: results/repair/<arm>/<model>/<lang>/*.json, replaced by repair_v2/, repair_v3/ and repair_v4/ where re-run (log V15, V17, V18)" + note, "",
         "| arm | model | lang | episodes | started correct | ended correct | improved | worse | rounds (mean) |", "|---|---|---|---|---|---|---|---|---|"]
    order = {"correct": 0, "silent_over": 1, "broken": 2, "broken_and_over": 3}
    found = False
    for arm in ("cex", "control"):
        groups = defaultdict(list)
        for (model, lang, _), e in episodes(arm).items():
            groups[(model, lang)].append(e)
        for (model, lang), eps in sorted(groups.items()):
            found = True
            st = [e["start_heldout"]["label"] for e in eps]
            fi = [e["final_heldout"]["label"] for e in eps]
            imp = sum(order.get(b, 4) < order.get(a, 4) for a, b in zip(st, fi))
            wor = sum(order.get(b, 4) > order.get(a, 4) for a, b in zip(st, fi))
            L.append(f"| {arm} | {model} | {lang} | {len(eps)} | {st.count('correct')} | {fi.count('correct')} | {imp} | {wor} | "
                     f"{sum(len(e['rounds']) for e in eps) / len(eps):.1f} |")
    if not found:
        L.append("| (no episodes yet) | | | | | | | | |")
    out_md.write_text("\n".join(L) + "\n", encoding="utf-8")


def structured_summary(out_md, sdir):
    L = ["# Structured-intent summary (held-out probes)", "", f"Source: {sdir.as_posix()}/<model>.jsonl", "",
         "| model | n | correct | silent_over | broken | broken_and_over | invalid json / schema / none | exact intent |", "|---|---|---|---|---|---|---|---|"]
    for f in sorted(sdir.glob("*.jsonl")):
        R = [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
        c = Counter(r["label"] for r in R)
        bad = c["invalid_json"] + c["schema_error"] + c["no_json"] + c["truncated"]
        ex = sum(1 for r in R if r.get("diff", {}).get("exact"))
        L.append(f"| {f.stem} | {len(R)} | {c['correct']} | {c['silent_over']} | {c['broken']} | {c['broken_and_over']} | {bad} | {ex} |")
    out_md.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/isolated.jsonl")
    a = ap.parse_args()
    tag = Path(a.run).stem          # every output file is named after the run file
    fig_dir = Path("results/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    run("scripts/tables.py", "--run", a.run)
    corrected = tag == "pairs"
    if not corrected:       # failure categories are quoted from the sampled-probe run (research log V21)
        # _v2: the labeller as fixed on 2026-11-28 (log V22); <run>_taxonomy_* without it are from the earlier one
        run("scripts/label_failures.py", "--run", a.run, "--tag", f"{tag}_v2")
    run("scripts/stats.py", "--run", a.run)
    run("scripts/compare_core.py", "--run", a.run)
    run("scripts/paired_tests.py", "--run", a.run)
    outcome_figure(tag, fig_dir)
    sdir, episodes = sources(a.run)
    prefix, note = ("pairs_", "; labels changed by results/repair_pairs.json") if corrected else ("", "")
    repair_summary(Path(f"results/tables/{prefix}repair_summary.md"), episodes, note)
    structured_summary(Path(f"results/tables/{prefix}structured_summary.md"), sdir)
    print("done: results/tables, results/taxonomy, results/figures")


if __name__ == "__main__":
    main()
