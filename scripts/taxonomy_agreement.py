"""Agreement between the automatic labeller (src/opendoor/taxonomy.py) and the hand codes in
results/taxonomy/manual/codes_*.json (coded from the request and policy text only, before any automatic label was seen).

Per category: Cohen's kappa on presence/absence over the sampled answers, plus raw agreement and counts.
Writes results/taxonomy/agreement.md.  Uses the scored run named by --run (default run1) so the labeller sees the same probe results.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tables import load, pkey  # noqa: E402
from opendoor.taxonomy import CATEGORIES, label  # noqa: E402


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--manual", default="results/taxonomy/manual")
    ap.add_argument("--key", default="results/taxonomy/manual_key/key.json")
    ap.add_argument("--out", default="results/taxonomy/agreement.md")
    a = ap.parse_args()
    key = json.loads(Path(a.key).read_text(encoding="utf-8"))
    hand = {}
    for f in sorted(Path(a.manual).glob("codes_*.json")):
        hand.update(json.loads(f.read_text(encoding="utf-8")))
    recs, probes = load(a.run)
    idx = {(r["model"], r["lang"], r["prompt_id"], r["intent"]): r for r in recs}
    auto = {}
    for hid, k in key.items():
        r = idx[(k["model"], k["lang"], k["prompt_id"], k["intent"])]
        auto[hid] = label(r, probes.get(pkey(r), []))
    ids = sorted(set(hand) & set(auto))
    L = [f"# Agreement: automatic labeller vs hand coding ({len(ids)} answers)", "",
         f"Missing hand codes for {len(set(key) - set(hand))} sampled answers.", "",
         "| category | hand n | auto n | both | kappa | raw agree |", "|---|---|---|---|---|---|"]
    ks = []
    for c in CATEGORIES:
        h = [c in hand[i] for i in ids]
        u = [c in auto[i] for i in ids]
        if not any(h) and not any(u):
            continue
        k = kappa(h, u)
        ks.append(k) if k is not None else None
        L.append(f"| {c} | {sum(h)} | {sum(u)} | {sum(x and y for x, y in zip(h, u))} | "
                 f"{'n/a' if k is None else f'{k:.2f}'} | {sum(x == y for x, y in zip(h, u)) / len(ids):.2f} |")
    exact = sum(set(hand[i]) == set(auto[i]) for i in ids)
    L += ["", f"Mean per-category kappa: {sum(ks) / len(ks):.2f} over {len(ks)} categories.",
          f"Answers where the full label sets are identical: {exact}/{len(ids)} ({100 * exact / len(ids):.0f}%).", ""]
    # disagreements, for the codebook review
    L += ["## Disagreements (hand vs auto)", ""]
    for i in ids:
        h, u = set(hand[i]), set(auto[i])
        if h != u:
            L.append(f"- {i} ({key[i]['model']} {key[i]['lang']} {key[i]['intent']}): hand-only {sorted(h - u)}; auto-only {sorted(u - h)}")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
