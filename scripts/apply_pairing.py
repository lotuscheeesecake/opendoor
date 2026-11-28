"""Add the openings found by scripts/pairing_check.py to the scores (no Docker, no network).

    python scripts/apply_pairing.py

An answer whose extra source-and-port probes got through is over-permissive: `correct` becomes `silent_over` and
`broken` becomes `broken_and_over`. Nothing else changes and no stored score is edited. Reads
results/pairing_check.json and writes
  results/scored/pairs.jsonl      free-text scores; changed rows get the passed probes added to their probe set
  results/structured_pairs/       structured-intent scores
  results/repair_pairs.json       repair start and final labels that change (read by repair_io for the `pairs` run)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from opendoor import gateway as gw  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.probes import severity  # noqa: E402
from pairing_check import extra_probes  # noqa: E402
from repair_io import episodes  # noqa: E402
from tables import load, pkey  # noqa: E402

UPGRADE = {"correct": "silent_over", "broken": "broken_and_over"}
SIG = ("dir", "ipv", "proto", "port", "src", "dst")


def weigh(it: Intent, p: dict) -> float:
    if getattr(it, "kind", "host") == "gateway":
        return gw._severity(gw.zone_of(p["src"]), gw.zone_of(p["dst"]), p["proto"], p["port"])
    return severity(it, p["dir"], p["proto"], p["port"], p["remote"], p["ipv"], p["reason"])


def write_lines(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")


def main():
    found = json.loads(Path("results/pairing_check.json").read_text(encoding="utf-8"))["found"]
    free = {(f["model"], f["lang"], f["prompt_id"], f["intent"]): f for f in found if f["set"] == "free"}
    struct = {(f["model"], f["lang"], f["intent"]): f for f in found if f["set"] == "structured"}
    repair = {(f["set"].split("_")[1], f["model"], f["lang"], f["intent"]): f for f in found
              if f["set"].startswith("repair_")}

    recs, probes = load("results/scored/isolated.jsonl")
    pdir = Path("results/scored/probes")
    changed = 0
    for r in recs:
        f = free.get((r["model"], r["lang"], r["prompt_id"], r["intent"]))
        if f is None:
            continue
        assert r["label"] == f["label"], (f, r["label"])
        it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
        hit = {tuple(x[k] for k in SIG) for x in f["passed"]}
        old = probes[pkey(r)]
        new = [p for p in extra_probes(it, r["script"]) if tuple(p.get(k) for k in SIG) in hit]
        assert len(new) == f["n_passed"], (f["intent"], len(new), f["n_passed"])
        start = max(p["id"] for p in old) + 1
        for i, p in enumerate(new):
            p["id"], p["severity"] = start + i, weigh(it, p)
        merged = old + new
        sha = hashlib.sha256(json.dumps(merged, sort_keys=True).encode()).hexdigest()[:16]
        (pdir / f"{sha}.json").write_text(json.dumps(merged, sort_keys=True), encoding="utf-8")
        r.update(label=UPGRADE[r["label"]], probes_sha=sha, pairing_passed=len(new), over=True,
                 silent_over=r["label"] == "correct", n_forbidden_passed=r["n_forbidden_passed"] + len(new),
                 got={**r["got"], **{str(p["id"]): "a" for p in new}})
        changed += 1
    assert changed == len(free), (changed, len(free))
    write_lines(Path("results/scored/pairs.jsonl"), recs)

    s_changed = 0
    for path in sorted(Path("results/structured").glob("*.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for r in rows:
            for lang in ("iptables", "nftables"):
                f = struct.get((r.get("model"), lang, r["intent"]))
                if f is None:
                    continue
                assert r[lang]["label"] == f["label"], (f, r[lang])
                r[lang] = {**r[lang], "label": UPGRADE[f["label"]],
                           "n_forbidden_passed": r[lang]["n_forbidden_passed"] + f["n_passed"]}
                s_changed += 1
            if "iptables" in r:
                r["label"] = r["iptables"]["label"]     # as scripts/run_structured.py does
        write_lines(Path("results/structured_pairs") / path.name, rows)
    assert s_changed == len(struct), (s_changed, len(struct))

    changes = []
    for arm in ("cex", "control"):
        for (model, lang, intent), e in sorted(episodes(arm).items()):
            for step, f in (("start_heldout", free.get((model, lang, "P0", intent))),
                            ("final_heldout", repair.get((arm, model, lang, intent)))):
                if f is None:
                    continue
                label = e[step]["label"]
                if step == "start_heldout" and label not in UPGRADE:
                    continue
                changes.append({"arm": arm, "model": model, "lang": lang, "intent": intent, "step": step,
                                "from": label, "to": UPGRADE[label]})
    Path("results/repair_pairs.json").write_text(json.dumps(changes, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"free text: {changed} rows changed; structured: {s_changed} policies changed; "
          f"repair: {sum(c['step'] == 'final_heldout' for c in changes)} final and "
          f"{sum(c['step'] == 'start_heldout' for c in changes)} start labels changed")


if __name__ == "__main__":
    main()
