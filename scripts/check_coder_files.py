"""Checks on the downloaded files of the human coders (no Docker, no network).

    python scripts/check_coder_files.py path/to/second_coder_file.json

Two things that can be read from the files themselves:
- Order of ticks. The coding sheet saves an answer's categories in the order the boxes appear on the sheet, whatever
  order they are clicked in. A list in any other order was not written by ticking boxes in that sheet.
- Likeness of the two files on the answers both coded: how many tick lists and notes are the same, and how alike the
  notes are (difflib ratio, 0 to 1), against pairs of notes about different answers.

Writes counts only (no notes, no names) to results/taxonomy/coder_file_checks.json. It says nothing about who or what
wrote a file.
"""
import argparse
import difflib
import hashlib
import json
import re
import statistics
from pathlib import Path

TAX = Path("results/taxonomy")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sheet_order(page: str) -> list[str]:
    start = re.search(r"GROUPS\s*=\s*(?=\[)", page).end()
    return [c for _, cats in json.JSONDecoder().raw_decode(page[start:])[0] for c, _ in cats]


def tick_order(data: dict, order: list[str]) -> dict:
    lists = [v for k, v in data.items() if not k.startswith("_") and len(v) > 1]
    return {"answers_with_two_or_more_ticks": len(lists),
            "not_in_sheet_order": sum(v != sorted(v, key=order.index) for v in lists)}


def alike(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def likeness(first: dict, second: dict, key: dict) -> dict:
    pairs = [(k["first_coder_item"], h) for h, k in sorted(key.items()) if k["first_coder_item"] and h in second]
    one, two = first.get("_notes", {}), second.get("_notes", {})
    noted = [(a, b) for a, b in pairs if one.get(a, "").strip() and two.get(b, "").strip()]
    same = [alike(one[a], two[b]) for a, b in noted]
    # each second-coder note against the first coder's note on the next shared answer: the likeness chance would give
    other = [alike(one[noted[(i + 1) % len(noted)][0]], two[b]) for i, (_, b) in enumerate(noted)]
    out = {"shared_answers": len(pairs),
           "same_set_of_ticks": sum(set(first.get(a, [])) == set(second[b]) for a, b in pairs),
           "same_list_in_same_order": sum(first.get(a) == second[b] for a, b in pairs),
           "shared_answers_with_both_notes": len(noted)}
    if noted:
        out |= {"identical_notes": sum(one[a] == two[b] for a, b in noted),
                "median_note_likeness_same_answer": round(statistics.median(same), 3),
                "median_note_likeness_different_answers": round(statistics.median(other), 3)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("second")
    ap.add_argument("--out", default=str(TAX / "coder_file_checks.json"), help="report file; a new file received gets its own")
    a = ap.parse_args()
    first_path = TAX / "human_codes" / "codes_coder1.json"
    first, second, key = read(first_path), read(a.second), read(TAX / "human2_key" / "key.json")
    out = {}
    for name, path, data, folder in (("coder1", first_path, first, "human"), ("coder2", Path(a.second), second, "human2")):
        order = sheet_order((TAX / folder / "coding_sheet.html").read_text(encoding="utf-8"))
        notes = [n for n in data.get("_notes", {}).values() if n.strip()]
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        out[name] = {"sha256_lf": hashlib.sha256(raw).hexdigest(),
                     "answers": sum(not k.startswith("_") for k in data), "answers_with_notes": len(notes),
                     # the sheet's Download button saves such an answer as an empty list
                     "answers_holding_none_of_these": sum("none_of_these" in v for k, v in data.items() if not k.startswith("_")),
                     **tick_order(data, order)}
    out["between_files"] = likeness(first, second, key)
    dest = Path(a.out)
    dest.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))
    print("written", dest)


if __name__ == "__main__":
    main()
