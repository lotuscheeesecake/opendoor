"""Apply the failure taxonomy (src/opendoor/taxonomy.py) to a scored run.

Writes results/taxonomy/<tag>_labels.jsonl (one line per answer: ids, all categories, primary) and
results/tables/<tag>_taxonomy_{model,lang}.md (share of NON-CORRECT answers carrying each category).
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tables import load, pkey  # noqa: E402
from opendoor.taxonomy import CATEGORIES, label, primary  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--tag", default="run1")
    a = ap.parse_args()
    recs, probes = load(a.run)
    outd = Path("results/taxonomy")
    outd.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in recs:
        cats = label(r, probes.get(pkey(r), []))
        rows.append({"model": r["model"], "lang": r["lang"], "prompt_id": r["prompt_id"], "intent": r["intent"],
                     "tier": r["tier"], "strict_label": r["label"] if not r.get("truncated") else "truncated",
                     "categories": cats, "primary": primary(cats)})
    with open(outd / f"{a.tag}_labels.jsonl", "w", encoding="utf-8") as fh:
        for x in rows:
            fh.write(json.dumps(x) + "\n")
    bad = [x for x in rows if x["categories"]]
    for key in ("model", "lang", "tier"):
        g = defaultdict(list)
        for x in bad:
            g[x[key]].append(x)
        L = [f"# Failure categories by {key} ({a.tag})", "",
             "Share of non-correct answers in the group carrying the category (an answer can carry several).", "",
             "| category | " + " | ".join(f"{k} (n={len(v)})" for k, v in sorted(g.items())) + " | all (n=%d) |" % len(bad),
             "|---|" + "---|" * (len(g) + 1)]
        for c in CATEGORIES:
            cells = [f"{100 * sum(c in x['categories'] for x in v) / len(v):.0f}%" for k, v in sorted(g.items())]
            allp = 100 * sum(c in x["categories"] for x in bad) / max(1, len(bad))
            if allp:
                L.append(f"| {c} | " + " | ".join(cells) + f" | {allp:.0f}% |")
        (Path("results/tables") / f"{a.tag}_taxonomy_{key}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(len(rows), "answers;", len(bad), "non-correct")
    print(Counter(x["primary"] for x in bad).most_common())
    print("other_broken:", sum("other_broken" in x["categories"] for x in bad))
    print("unlabelled non-correct:", sum(1 for x in rows if x["strict_label"] not in ("correct",) and not x["categories"]))


if __name__ == "__main__":
    main()
