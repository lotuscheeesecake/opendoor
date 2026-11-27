"""Read repair episodes. An episode in results/repair_v2/ replaces the one with the same arm, model, language and
intent in results/repair/ (it was re-run after the extractor fix of 2026-11-27, research log V15)."""
import json
from pathlib import Path

DIRS = ("results/repair", "results/repair_v2")   # later wins
OVER = ("silent_over", "broken_and_over")


def episodes(arm: str) -> dict:
    """{(model, lang, intent): episode} for finished episodes of one arm."""
    out = {}
    for base in DIRS:
        for f in sorted(Path(base, arm).glob("*/*/*.json")):
            e = json.loads(f.read_text(encoding="utf-8"))
            if "final_heldout" in e:
                out[(f.parts[-3], f.parts[-2], f.stem)] = e | {"source": base}
    return out
