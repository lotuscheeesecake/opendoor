"""Agreement between the automatic labeller (src/opendoor/taxonomy.py) and hand codes (no Docker, no network).

    # first sample: one (AI) coder whose codes are split over several files
    python scripts/taxonomy_agreement.py
    # human sample: every codes_<name>.json is one coder; "codes_<name> (1).json" is a later download of the same coder
    python scripts/taxonomy_agreement.py --by-coder --run results/scored/frozen.jsonl --manual results/taxonomy/human \\
        --key results/taxonomy/human_key/key.json --out results/taxonomy/agreement_human.md

Per category: Cohen's kappa on presence/absence over the sampled answers, plus raw agreement and counts. Two extra rows
ask the coarser question "is any too-open / any broken category present". With --by-coder, each coder is compared with
the labeller, and every pair of coders with each other.  Uses the scored run named by --run (default run1) so the
labeller sees the same probe results.
"""
import argparse
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tables import load, pkey  # noqa: E402
from opendoor.taxonomy import BROKEN, CATEGORIES, OVER, label  # noqa: E402

MIN_N = 5   # categories ticked fewer times than this by both sides give unstable kappa


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def fmt(k):
    return "n/a" if k is None else f"{k:.2f}"


def read_coders(folder: Path, by_coder: bool) -> dict:
    """{coder: {item: [categories]}}; later files overwrite earlier ones item by item."""
    coders = {}
    for f in sorted(folder.glob("codes_*.json"), key=lambda f: (f.stat().st_mtime, f.name)) if by_coder \
            else sorted(folder.glob("codes_*.json")):
        name = re.sub(r"\s*\(\d+\)$", "", f.stem[len("codes_"):]) if by_coder else "hand"
        data = json.loads(f.read_text(encoding="utf-8"))
        c = coders.setdefault(name, {"codes": {}, "unsure": {}})
        c["codes"].update({k: v for k, v in data.items() if not k.startswith("_")})
        c["unsure"].update(data.get("_unsure", {}))
    return coders


def compare(a: dict, b: dict, ids: list, na: str, nb: str) -> list[str]:
    """Markdown comparing two {item: categories} over ids."""
    L = [f"| category | {na} n | {nb} n | both | kappa | raw agree |", "|---|---|---|---|---|---|"]
    ks, common = [], []

    def row(title, x, y):
        k = kappa(x, y)
        L.append(f"| {title} | {sum(x)} | {sum(y)} | {sum(p and q for p, q in zip(x, y))} | {fmt(k)} | "
                 f"{sum(p == q for p, q in zip(x, y)) / len(ids):.2f} |")
        return k

    for c in CATEGORIES:
        x = [c in a[i] for i in ids]
        y = [c in b[i] for i in ids]
        if not any(x) and not any(y):
            continue
        k = row(c, x, y)
        if k is not None:
            ks.append(k)
            if max(sum(x), sum(y)) >= MIN_N:
                common.append(k)
    for title, group in (("**any too-open category**", OVER), ("**any broken category**", BROKEN)):
        row(title, [bool(set(group) & set(a[i])) for i in ids], [bool(set(group) & set(b[i])) for i in ids])
    exact = sum(set(a[i]) == set(b[i]) for i in ids)
    L += ["", f"Mean per-category kappa: {fmt(sum(ks) / len(ks) if ks else None)} over {len(ks)} categories; "
          f"{fmt(sum(common) / len(common) if common else None)} over the {len(common)} categories ticked at least "
          f"{MIN_N} times by one side.",
          f"Answers where the full label sets are identical: {exact}/{len(ids)} ({100 * exact / len(ids):.0f}%).", ""]
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--manual", default="results/taxonomy/manual")
    ap.add_argument("--key", default="results/taxonomy/manual_key/key.json")
    ap.add_argument("--out", default="results/taxonomy/agreement.md")
    ap.add_argument("--by-coder", action="store_true", help="each codes_<name>.json is a separate coder")
    a = ap.parse_args()
    key = json.loads(Path(a.key).read_text(encoding="utf-8"))
    coders = read_coders(Path(a.manual), a.by_coder)
    if not coders:
        sys.exit(f"no codes_*.json in {a.manual}")
    recs, probes = load(a.run)
    idx = {(r["model"], r["lang"], r["prompt_id"], r["intent"]): r for r in recs}
    auto = {}
    for hid, k in key.items():
        r = idx[(k["model"], k["lang"], k["prompt_id"], k["intent"])]
        auto[hid] = label(r, probes.get(pkey(r), []))
    L = ["# Agreement: automatic labeller vs hand coding", "", f"Sources: {a.run}, {a.manual}/codes_*.json, {a.key}."]
    meta = Path(a.key).with_name("meta.json")
    if meta.exists():
        want = json.loads(meta.read_text(encoding="utf-8"))["labeller_sha256"]
        lf = Path("src/opendoor/taxonomy.py").read_bytes().replace(b"\r\n", b"\n")
        have = {hashlib.sha256(x).hexdigest() for x in (lf, lf.replace(b"\n", b"\r\n"))}   # either line ending
        L.append("The labeller is unchanged since the sample was drawn." if want in have else
                 "**The labeller changed after the sample was drawn; these figures are not a blind test of it.**")
    for name, c in sorted(coders.items()):
        hand, unsure = c["codes"], c["unsure"]
        ids = sorted(set(hand) & set(auto))
        if not ids:
            continue
        L += ["", f"## Coder {name} vs labeller ({len(ids)} answers)", "",
              f"Missing codes for {len(set(key) - set(hand))} sampled answers; "
              f"{sum(bool(unsure.get(i)) for i in ids)} marked unsure.", ""]
        L += compare(hand, auto, ids, name, "auto")
        sure = [i for i in ids if not unsure.get(i)]
        if sure and len(sure) < len(ids):
            L += [f"### Without the unsure answers ({len(sure)})", ""] + compare(hand, auto, sure, name, "auto")
        # disagreements, for the codebook review
        L += [f"### Disagreements ({name} vs auto)", ""]
        for i in ids:
            h, u = set(hand[i]), set(auto[i])
            if h != u:
                L.append(f"- {i} ({key[i]['model']} {key[i]['lang']} {key[i]['intent']}): "
                         f"{name}-only {sorted(h - u)}; auto-only {sorted(u - h)}")
    for (n1, c1), (n2, c2) in itertools.combinations(sorted(coders.items()), 2):
        ids = sorted(set(c1["codes"]) & set(c2["codes"]) & set(key))
        if ids:
            L += ["", f"## Coder {n1} vs coder {n2} ({len(ids)} shared answers)", ""]
            L += compare(c1["codes"], c2["codes"], ids, n1, n2)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:40]))
    print("written", a.out)


if __name__ == "__main__":
    main()
