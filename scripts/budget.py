"""Budget table: measured tokens per answer (answers generated since --since), documented daily token caps,
answers per day, and what remains of the core subset (90 intents x 2 languages x P0,P1) per model."""
import argparse, glob, json, datetime as dt
from collections import defaultdict
from pathlib import Path
CAP = {"gpt-oss-120b": 200_000, "gpt-oss-20b": 200_000, "qwen3.8-27b": 200_000}   # Groq docs page, read 2026-11-19
REQ_DAY = {"nemotron3-ultra": 50}                                                    # OpenRouter docs, 50 requests/day
ap = argparse.ArgumentParser(); ap.add_argument("--since", default="2026-11-19"); ap.add_argument("--out", default="results/budget.md")
a = ap.parse_args()
core = json.load(open("configs/core_subset.json"))["ids"]
have = defaultdict(set); rows = defaultdict(list)
for f in glob.glob("results/raw/*/*/*/*.json"):
    r = json.load(open(f, encoding="utf-8")); have[r["model"]].add((r["lang"], r["prompt_id"], r["intent"]))
    if r["ts"] >= a.since: rows[r["model"]].append(r)
L = ["| Model | New answers | Mean tokens/answer (in+out) | Truncated | Daily cap | Answers/day | Core cells missing (of 360) | Days to finish core |", "|---|---|---|---|---|---|---|---|"]
for m in sorted(set(have) | set(rows)):
    rs = rows.get(m, [])
    miss = sum(1 for l in ("iptables", "nftables") for p in ("P0", "P1") for i in core if (l, p, i) not in have[m])
    if rs:
        tok = sum(x["usage"]["in"] + x["usage"]["out"] for x in rs) / len(rs); tr = sum(1 for x in rs if x.get("finish_reason") == "length")
    else: tok = tr = 0
    if m in CAP and tok: per = CAP[m] / tok; cap = f"{CAP[m]:,} tokens"
    elif m in REQ_DAY: per = REQ_DAY[m]; cap = "50 requests"
    else: per = None; cap = "not measured"
    L.append(f"| {m} | {len(rs)} | {tok:.0f} | {tr} | {cap} | {per and f'{per:.0f}'} | {miss} | {per and f'{miss / per:.1f}'} |")
Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
