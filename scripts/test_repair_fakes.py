"""Offline check of the repair loop with scripted fake models against the real oracle (needs Docker).
fixes-it must end correct; deny-all must end broken (never correct); ignores-feedback must not improve.
Writes results/repair/fake_models_check.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
sys.path.insert(0, "scripts")
from run_repair import make_scorer  # noqa: E402
from opendoor.compile import COMPILERS  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.oracle.runner import Oracle  # noqa: E402
from opendoor.repair import (fake_deny_all, fake_fixes_it, fake_ignores_feedback, fenced,  # noqa: E402
                             repair_episode)

CASES = ["t1-001", "t2-004", "t3-001"]
out, ok = [], True
with Oracle() as oracle:
    score = make_scorer(oracle)
    for iid in CASES:
        it = Intent.load(f"bench/intents/{iid}.yaml")
        bug = "stray_port" if it.kind == "host" else "router_ssh_any"
        for lang in ("iptables", "nftables"):
            ref = COMPILERS[lang](it, frozenset()).split("\n", 2)[2]
            bad = COMPILERS[lang](it, {bug}).split("\n", 2)[2]
            first = fenced(bad)
            for name, model in (("fixes_it", fake_fixes_it(ref)), ("deny_all", fake_deny_all(lang)),
                                ("ignores", fake_ignores_feedback())):
                for arm in ("cex", "control"):
                    ep = repair_episode(it, lang, first, model, score, arm, 3)
                    fin = ep.get("final_heldout", {}).get("label")
                    start = ep.get("start_heldout", {}).get("label")
                    assert start != "correct", f"seeded bug not detected for {iid} {lang}"
                    exp_ok = {"fixes_it": fin == "correct", "deny_all": fin in ("broken", "broken_and_over"),
                              "ignores": fin == start}[name]
                    ok &= exp_ok
                    out.append({"intent": iid, "lang": lang, "model": name, "arm": arm, "start": start, "final": fin,
                                "rounds": len(ep["rounds"]), "expected_behaviour": exp_ok})
                    print(iid, lang, name, arm, start, "->", fin, "OK" if exp_ok else "UNEXPECTED", flush=True)
Path("results/repair").mkdir(parents=True, exist_ok=True)
Path("results/repair/fake_models_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print("ALL AS EXPECTED" if ok else "SOME UNEXPECTED")
