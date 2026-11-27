"""Counterexample-guided repair runs (RQ3). See src/opendoor/repair.py.

For every P0 answer (from a scored run) that has a policy and is not correct, run a repair episode with the chosen
arm and model. Results: results/repair/<arm>/<model>/<lang>/<intent>.json (resumable; never overwritten).
Uses the model API (counts against free-tier limits), so run it only when generation is not competing for tokens.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from opendoor.evaluate import outcome  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.llm import DailyLimit, complete  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402
from opendoor.repair import repair_episode  # noqa: E402
from run_models import load_dotenv  # noqa: E402


def make_scorer(oracle):
    n = [0]

    def score(it, script, split):
        probes = make_probes(it, script, split)
        n[0] += 1
        res = next(iter(oracle.run([make_job(f"rep{n[0]}", it, script, probes)])))
        o = outcome(probes, res)
        if o["status"] != "ok":
            raise RuntimeError(f"oracle error: {o.get('error')}")
        return {**o, "probes": probes, "got": {k: v[0] for k, v in res["got"].items()}}
    return score


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/run1.jsonl")
    ap.add_argument("--raw", default="results/raw")
    ap.add_argument("--model", required=True)
    ap.add_argument("--arm", choices=["cex", "control"], default="cex")
    ap.add_argument("--langs", nargs="+", default=["iptables", "nftables"])
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", nargs="*", help="run only these intent ids")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", default="0/1", help="k/n: run every n-th episode starting at k, so n workers do not overlap")
    ap.add_argument("--config", default="configs/models.yaml")
    ap.add_argument("--out", default="results/repair")
    a = ap.parse_args()
    mc = yaml.safe_load(open(a.config))["models"][a.model]

    recs = [json.loads(line) for line in open(a.run, encoding="utf-8") if line.strip()]
    todo = [r for r in recs if r["model"] == a.model and r["prompt_id"] == "P0" and r["lang"] in a.langs
            and r["label"] not in ("correct", "no_policy") and not r.get("truncated")]
    if a.only:
        todo = [r for r in todo if r["intent"] in a.only]
    if a.limit:
        todo = todo[: a.limit]
    k, n = map(int, a.shard.split("/"))
    todo = todo[k::n]
    print(f"{len(todo)} episodes for {a.model} arm={a.arm}", flush=True)
    t0 = time.time()
    with Oracle() as oracle:
        score = make_scorer(oracle)
        for i, r in enumerate(todo, 1):
            out = Path(a.out) / a.arm / a.model / r["lang"] / f"{r['intent']}.json"
            if out.exists():
                continue
            it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
            first = json.loads((Path(a.raw) / a.model / r["lang"] / "P0" / f"{r['intent']}.json").read_text(encoding="utf-8"))

            def ask(prompt, it=it, lang=r["lang"]):
                while True:
                    try:
                        return complete(mc, prompt, intent=it, lang=lang)
                    except DailyLimit:
                        print(f"{a.model}: daily limit, waiting 20 min", flush=True)
                        time.sleep(1200)

            ep = repair_episode(it, r["lang"], first["text"], ask, score, a.arm, a.rounds)
            ep.update(model=a.model, tier=it.tier)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(ep, indent=1), encoding="utf-8")
            if i % 10 == 0:
                print(f"  {i}/{len(todo)} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
