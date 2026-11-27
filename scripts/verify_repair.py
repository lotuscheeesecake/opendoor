"""Re-score every step of every repair episode with the current extractor and test harness, and compare with what the
episode recorded. This checks that episodes run before a harness fix (research log V17) still hold.

An episode holds if each scored step (start on both probe splits, every round that returned a policy, the final policy
on the held-out split) gives the recorded outcome again. Behaviour fields must match; `syntax_ok` (whether the script
loaded without any error) is reported separately because it does not enter the feedback the model saw.
Episodes run before commit 531b25a did not keep the model's replies; for those the intermediate rounds cannot be
re-scored, so only the start and the stored final policy (with the current reload filter applied) are checked.

  python scripts/verify_repair.py --work DIR --shard 0/4     score (resumable; one file per shard in DIR)
  python scripts/verify_repair.py --work DIR --report FILE   compare and write the report (JSON), no Docker needed
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from opendoor.evaluate import outcome  # noqa: E402
from opendoor.extract import _drop_unwritten_loads, extract  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402
from repair_io import episodes  # noqa: E402

BEHAVIOUR = ("label", "n_required_failed", "n_forbidden_passed", "exposure", "max_severity")


def job_id(intent: str, script: str, split: str) -> str:
    return f"{intent}|{split}|{hashlib.sha256(script.encode()).hexdigest()[:20]}"


def steps(arm: str, key: tuple, ep: dict):
    """Yield (step name, script, split, recorded summary) for one episode, and last whether the final script text is the
    one the current extractor produces."""
    model, lang, intent = key
    first = json.loads(Path("results/raw", model, lang, "P0", f"{intent}.json").read_text(encoding="utf-8"))
    script = extract(first["text"], lang)["script"]
    yield "start", script, "dev", ep["start"]
    yield "start_heldout", script, "heldout", ep["start_heldout"]
    scored = [r for r in ep["rounds"] if "n_forbidden_passed" in r]   # others kept the previous policy
    if all("reply" in r for r in scored):
        for r in scored:
            script = extract(r["reply"], lang)["script"]
            yield f"round{r['round']}", script, "dev", r
    else:
        script = _drop_unwritten_loads(ep["final_script"])
        yield "final_dev", script, "dev", ep["final_dev"]
    yield "final_heldout", script, "heldout", ep["final_heldout"]


def all_steps():
    for arm in ("cex", "control"):
        for key, ep in sorted(episodes(arm).items()):
            got = list(steps(arm, key, ep))
            yield arm, key, ep, got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--report")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    done = {}
    for f in work.glob("*.jsonl"):
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["job_id"]] = r

    wanted = {}
    for _, key, _, got in all_steps():
        for _, script, split, _ in got:
            wanted[job_id(key[2], script, split)] = (key[2], script, split)

    if a.report:
        missing = set(wanted) - set(done)
        if missing:
            sys.exit(f"{len(missing)} of {len(wanted)} jobs are not scored yet")
        rows, n_steps, syntax_only = [], 0, []
        n_ep = unchecked = 0
        for arm, key, ep, got in all_steps():
            n_ep += 1
            unchecked += sum("n_forbidden_passed" in r and "reply" not in r for r in ep["rounds"])
            for name, script, split, rec in got:
                n_steps += 1
                new = done[job_id(key[2], script, split)]
                diff = {f: [rec.get(f), new.get(f)] for f in BEHAVIOUR if rec.get(f) != new.get(f)}
                row = {"arm": arm, "model": key[0], "lang": key[1], "intent": key[2], "source": ep["source"],
                       "step": name}
                if diff:
                    rows.append(row | {"diff": diff})
                elif rec.get("syntax_ok") != new.get("syntax_ok"):
                    syntax_only.append(row | {"syntax_ok": [rec.get("syntax_ok"), new.get("syntax_ok")]})
            if got[-1][1] != ep["final_script"]:
                syntax_only.append({"arm": arm, "model": key[0], "lang": key[1], "intent": key[2],
                                    "source": ep["source"], "step": "final_script_text"})
        out = {"episodes": n_ep, "steps": n_steps, "distinct_jobs": len(wanted), "rounds_without_reply": unchecked,
               "behaviour_differs": rows, "other_differences": syntax_only}
        Path(a.report).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{n_ep} episodes, {n_steps} steps: {len(rows)} differ in behaviour, {len(syntax_only)} otherwise; "
              f"{unchecked} intermediate rounds have no stored reply")
        return

    k, n = map(int, a.shard.split("/"))
    todo = [j for j in sorted(wanted)[k::n] if j not in done]
    print(f"{len(todo)} jobs in shard {a.shard} ({len(wanted)} distinct in total)", flush=True)
    intents, jobs, probes_of = {}, [], {}
    for j in todo:
        iid, script, split = wanted[j]
        if iid not in intents:
            intents[iid] = Intent.load(Path("bench/intents") / f"{iid}.yaml")
        probes_of[j] = make_probes(intents[iid], script, split)
        jobs.append(make_job(j, intents[iid], script, probes_of[j]))
    t0 = time.time()
    left = {job["job_id"]: job for job in jobs}
    with open(work / f"shard{k}.jsonl", "a", encoding="utf-8") as fh, Oracle() as oracle:
        def results():
            try:
                yield from oracle.run(list(left.values()))
            except RuntimeError as e:
                print(f"batch failed ({str(e)[-100:]!r}); running remaining jobs one at a time", flush=True)
                for job in list(left.values()):
                    yield from oracle.run([job])
        for i, res in enumerate(results(), 1):
            o = outcome(probes_of[res["job_id"]], res)
            if o["status"] != "ok":
                raise RuntimeError(f"oracle error in {res['job_id']}: {o.get('error')}")
            left.pop(res["job_id"])
            fh.write(json.dumps({"job_id": res["job_id"], "syntax_ok": o.get("syntax_ok"),
                                 **{f: o.get(f) for f in BEHAVIOUR}}) + "\n")
            fh.flush()
            if i % 100 == 0:
                print(f"  {i}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
