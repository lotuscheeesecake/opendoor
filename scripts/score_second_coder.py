"""Score the second coder (no Docker, no network).

    python scripts/score_second_coder.py path/to/codes_human2.json

Writes an anonymous copy (item codes and unsure flags only; notes are left out) to
results/taxonomy/human_codes2/codes_coder2.json and results/taxonomy/agreement_second_coder.md with three comparisons:
the two people on the shared answers; the second coder against the fixed labeller on the answers no person had coded
(the blind figure); and the second coder against the labeller on the shared answers (not blind: the labeller was changed
after the first coder's codes on them).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tables import load, pkey  # noqa: E402
from taxonomy_agreement import compare  # noqa: E402
from opendoor.taxonomy import CATEGORIES, label  # noqa: E402

KEY = ("model", "lang", "prompt_id", "intent")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def anonymise(data: dict, key: dict) -> dict:
    """Item codes and unsure flags of a downloaded file; anything else (names, notes) is dropped."""
    codes = {k: v for k, v in data.items() if k in key}
    bad = sorted({c for v in codes.values() for c in v} - set(CATEGORIES) - {"other_broken"})
    if bad:
        sys.exit(f"unknown categories in the file: {bad}")
    unsure = {k: bool(v) for k, v in data.get("_unsure", {}).items() if k in key and v}
    return codes | {"_unsure": unsure}


def report(second: dict, first: dict, key: dict, auto: dict, unchanged: bool) -> list[str]:
    ids = sorted(i for i in second if i in key)
    shared = [i for i in ids if key[i]["first_coder_item"]]
    fresh = [i for i in ids if not key[i]["first_coder_item"]]
    L = ["# Agreement with the second human coder", "",
         f"{len(ids)} of {len(key)} sampled answers coded; {sum(i in second['_unsure'] for i in ids)} marked unsure.",
         "The labeller is unchanged since the sample was drawn." if unchanged else
         "**The labeller changed after the sample was drawn; the figures against it are not a blind test.**", ""]
    if shared:
        one = {i: first[key[i]["first_coder_item"]] for i in shared}
        L += [f"## Two people: coder 1 vs coder 2 ({len(shared)} shared answers)", ""]
        L += compare(one, second, shared, "coder1", "coder2")
    if fresh:
        L += [f"## Coder 2 vs fixed labeller, answers no person had coded ({len(fresh)}): blind", ""]
        L += compare(second, auto, fresh, "coder2", "auto")
    if shared:
        L += [f"## Coder 2 vs fixed labeller, shared answers ({len(shared)}): not blind", ""]
        L += compare(second, auto, shared, "coder2", "auto")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("codes")
    a = ap.parse_args()
    keyd = Path("results/taxonomy/human2_key")
    key, meta = read(keyd / "key.json"), read(keyd / "meta.json")
    second = anonymise(read(a.codes), key)
    if len(second) == 1:
        sys.exit("no item of the second sample in this file (is it the first coder's file?)")
    first = read("results/taxonomy/human_codes/codes_coder1.json")
    recs, probes = load(meta["run"])
    idx = {tuple(r[k] for k in KEY): r for r in recs}
    auto = {}
    for hid, k in key.items():
        r = idx[tuple(k[x] for x in KEY)]
        auto[hid] = label(r, probes.get(pkey(r), []))
    lab = Path("src/opendoor/taxonomy.py").read_bytes().replace(b"\r\n", b"\n")
    L = report(second, first, key, auto, hashlib.sha256(lab).hexdigest() == meta["labeller_sha256_lf"])
    copy = Path("results/taxonomy/human_codes2/codes_coder2.json")
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(json.dumps(second, indent=1) + "\n", encoding="utf-8", newline="\n")
    out = Path("results/taxonomy/agreement_second_coder.md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))
    print("written", out)


if __name__ == "__main__":
    main()
