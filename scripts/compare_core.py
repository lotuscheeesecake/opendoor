"""Free text (P0) against structured intent on the same core intents (no Docker, no network).

    python scripts/compare_core.py --run results/scored/isolated.jsonl

Free text: P0 answers for the 90 core intents, both languages (180 answers per model), under the three definitions of
"works" from tables.py. Structured: results/structured/<model>.jsonl, one JSON answer per intent compiled to both
languages; it counts as correct or over-permissive when the combined label says so (invalid JSON counts as neither).
Writes results/tables/<run>_core_comparison.md.
"""
import argparse
import json
from pathlib import Path

from repair_io import sources
from tables import classify, load, pkey

OVER = ("silent_over", "broken_and_over")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/isolated.jsonl")
    a = ap.parse_args()
    core = set(json.load(open("configs/core_subset.json"))["ids"])
    recs, probes = load(a.run)
    sdir = sources(a.run)[0]
    L = ["# Free text (P0) against structured intent, core intents", "",
         f"Sources: {a.run}, {sdir.as_posix()}/<model>.jsonl, configs/core_subset.json", "",
         "| model | free n | free correct strict | free correct requested | free correct ipv4 | free over-permissive "
         "| structured n | structured correct | structured over-permissive |",
         "|---|---|---|---|---|---|---|---|---|"]
    pct = lambda k, n: f"{k} ({100 * k / n:.0f}%)"  # noqa: E731
    for f in sorted(sdir.glob("*.jsonl")):
        m = f.stem
        free = [r for r in recs if r["model"] == m and r["prompt_id"] == "P0" and r["intent"] in core]
        S = [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
        if not free or not S:
            continue
        labels = {v: [classify(r, probes.get(pkey(r), []), v) for r in free] for v in ("strict", "requested", "ipv4")}
        n, s = len(free), len(S)
        L.append(f"| {m} | {n} | " + " | ".join(pct(labels[v].count("correct"), n) for v in labels) +
                 f" | {pct(sum(x in OVER for x in labels['strict']), n)} | {s} | "
                 f"{pct(sum(r['label'] == 'correct' for r in S), s)} | {pct(sum(r['label'] in OVER for r in S), s)} |")
    out = Path(f"results/tables/{Path(a.run).stem}_core_comparison.md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
