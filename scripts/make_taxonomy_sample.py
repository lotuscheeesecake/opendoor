"""Stratified 15% sample of non-correct answers that contain a policy, for hand coding the failure taxonomy.
Strata: model x language. Seed 20261120. Writes results/taxonomy/manual/sheet_NN.md (request + policy only, no
labels, no probe results; chunks of 20) and results/taxonomy/manual_key/key.json (ids)."""
import json, math, random, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, "src")
from opendoor.intent import Intent

recs = [json.loads(l) for l in open("results/scored/run1.jsonl", encoding="utf-8")]
recs = [r for r in recs if not r["truncated"] and r["label"] not in ("no_policy", "correct")]
strata = defaultdict(list)
for r in recs:
    strata[(r["model"], r["lang"])].append(r)
rng = random.Random(20261120)
pick = []
for k in sorted(strata):
    pool = sorted(strata[k], key=lambda r: (r["prompt_id"], r["intent"]))
    pick += rng.sample(pool, max(1, math.ceil(0.15 * len(pool))))
rng.shuffle(pick)
key, out = {}, Path("results/taxonomy/manual")
Path("results/taxonomy/manual_key").mkdir(exist_ok=True)
for c in range(0, len(pick), 20):
    L = ["# Taxonomy hand-coding sheet\n"]
    for i, r in enumerate(pick[c:c + 20], c + 1):
        it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
        mid = f"H{i:03d}"
        key[mid] = {k: r[k] for k in ("model", "lang", "prompt_id", "intent")}
        L += [f"\n---\n## {mid} ({r['lang']})\n", "**Request**\n", it.request + "\n",
              "```bash\n" + "\n".join(r["script"].splitlines()) + "\n```\n"]
    (out / f"sheet_{c // 20 + 1:02d}.md").write_text("\n".join(L), encoding="utf-8")
Path("results/taxonomy/manual_key/key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
print(len(pick), "sampled of", len(recs), {f"{m}/{l}": len(v) for (m, l), v in strata.items()})
