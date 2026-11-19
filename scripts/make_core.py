"""Fixed, seeded, tier-balanced core subset of the 200 intents (default 30 per tier).
Writes configs/core_subset.json: ids ordered round-robin across tiers so a partial run stays balanced."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from opendoor.intent import load_intents
SEED, N = 20261119, 30
by = {}
for it in load_intents("bench/intents"):
    by.setdefault(it.tier, []).append(it.id)
rng = random.Random(SEED)
pick = {t: sorted(rng.sample(ids, N)) for t, ids in sorted(by.items())}
for t in pick:
    rng2 = random.Random(SEED + 1); rng2.shuffle(pick[t])
order = [pick[t][i] for i in range(N) for t in sorted(pick)]
Path("configs/core_subset.json").write_text(json.dumps({"seed": SEED, "per_tier": N, "ids": order}, indent=1))
print(len(order), {t: len(v) for t, v in pick.items()})
