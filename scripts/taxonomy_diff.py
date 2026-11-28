"""What the two labeller fixes changed, and whether they match the measurement (no Docker, no network).

    python scripts/taxonomy_diff.py

Compares the labels of the earlier labeller (results/taxonomy/isolated_labels.jsonl) with the fixed one
(isolated_v2_labels.jsonl, written by label_failures.py) and with results/taxonomy/labeller_check.json, which records
on the real kernel which failed-load answers were as open as no firewall. Writes results/taxonomy/labeller_fix.json.
"""
import json
from collections import Counter
from pathlib import Path

KEY = ("model", "lang", "prompt_id", "intent")


def labels(name):
    rows = map(json.loads, Path(f"results/taxonomy/{name}_labels.jsonl").read_text(encoding="utf-8").splitlines())
    return {tuple(r[k] for k in KEY): r for r in rows}


def main():
    old, new = labels("isolated"), labels("isolated_v2")
    assert old.keys() == new.keys()
    check = json.loads(Path("results/taxonomy/labeller_check.json").read_text(encoding="utf-8"))
    measured = {tuple(a[k] for k in KEY) for a in check["load_error_without_fail_open"]["answers"]}
    gained, lost, confusion = Counter(), Counter(), Counter()
    before, after = Counter(), Counter()
    for k, o in old.items():
        a, b = set(o["categories"]), set(new[k]["categories"])
        before.update(a)
        after.update(b)
        gained.update(b - a)
        lost.update(a - b)
        if "syntax_error" in a and "fail_open" not in a and o["strict_label"] != "correct":
            confusion[f"measured_open={k in measured} fail_open_now={'fail_open' in b}"] += 1
    out = {"answers": len(old), "answers_with_changed_labels": sum(set(old[k]["categories"]) != set(new[k]["categories"]) for k in old),
           "load_error_without_fail_open_before": dict(confusion), "category_counts_before": dict(before),
           "category_counts_after": dict(after), "gained": dict(gained), "lost": dict(lost)}
    Path("results/taxonomy/labeller_fix.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("category")}, indent=1))


if __name__ == "__main__":
    main()
