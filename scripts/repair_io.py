"""Read repair episodes. Folders later in DIRS replace an episode with the same arm, model, language and intent: it was
re-run after a fix of 2026-11-27 (research log V15 for results/repair_v2/, V17 for results/repair_v3/, V18 for
results/repair_v4/)."""
import json
from pathlib import Path

DIRS = ("results/repair", "results/repair_v2", "results/repair_v3", "results/repair_v4")   # later wins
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


def sources(run: str):
    """(structured-score folder, episode reader) that belong to a free-text run file. The `pairs` run (research log V21)
    adds the openings found by scripts/pairing_check.py, written out by scripts/apply_pairing.py."""
    if Path(run).stem != "pairs":
        return Path("results/structured"), episodes
    changes = {(c["arm"], c["model"], c["lang"], c["intent"], c["step"]): c["to"]
               for c in json.loads(Path("results/repair_pairs.json").read_text(encoding="utf-8"))}

    def read(arm: str) -> dict:
        out = episodes(arm)
        for key, e in out.items():
            for step in ("start_heldout", "final_heldout"):
                to = changes.get((arm, *key, step))
                if to:
                    e = out[key] = e | {step: e[step] | {"label": to}}
        return out

    return Path("results/structured_pairs"), read
