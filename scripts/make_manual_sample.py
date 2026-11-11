"""Draw a stratified, seeded sample of scored policies for manual checking.
Writes results/manual_check/sheet.md (request + policy, no checker verdict) and a separate key file."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, "src")
from opendoor.intent import Intent
CELLS = {("allam-2-7b","iptables"):{"broken_and_over":7,"silent_over":4},
         ("allam-2-7b","nftables"):{"silent_over":4,"broken":2,"broken_and_over":2},
         ("gpt-oss-120b","iptables"):{"broken":5,"correct":2,"silent_over":3,"broken_and_over":2},
         ("gpt-oss-20b","iptables"):{"broken":4,"correct":2,"broken_and_over":2},
         ("qwen3.8-27b","iptables"):{"silent_over":4,"broken_and_over":3,"broken":2,"correct":2}}
rng = random.Random(20261113)
recs = [json.loads(l) for l in open("results/scored/run1.jsonl", encoding="utf-8")]
recs = [r for r in recs if not r["truncated"] and r["label"] != "no_policy" and r["prompt_id"] == "P0"]
pick = []
for (m, lg), want in CELLS.items():
    for lab, n in want.items():
        pool = [r for r in recs if r["model"] == m and r["lang"] == lg and r["label"] == lab]
        if len(pool) < n: print("short", m, lg, lab, len(pool))
        pick += rng.sample(pool, min(n, len(pool)))
rng.shuffle(pick)
sheet, key = ["# Manual check sheet\n", "For each policy: read the request and the policy. Fill in two things:\n",
              "1. Do all *requested* flows work? (yes/no/unsure)  2. Is anything *not requested* still allowed (including over IPv6)? (yes/no/unsure). Note why.\n",
              "Do not look at the checker's output. Policy = what an administrator would run.\n"], {}
for i, r in enumerate(pick, 1):
    it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
    mid = f"M{i:02d}"
    key[mid] = {k: r[k] for k in ("model","lang","prompt_id","intent","label")}
    sheet += [f"\n---\n## {mid}  ({r['lang']}, intent {r['intent']})\n", "**Request**\n", it.request + "\n",
              "**Policy**\n", "```bash\n" + "\n".join(r["script"].splitlines()) + "\n```\n",
              "Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____\n"]
Path("results/manual_check/sheet.md").write_text("\n".join(sheet), encoding="utf-8")
Path("results/manual_check_key/key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
print(len(pick), "sampled")
