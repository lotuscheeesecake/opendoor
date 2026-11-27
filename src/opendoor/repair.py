"""Counterexample-guided repair (RQ3).

A repair episode starts from one model answer that has a policy and is not correct. Each round the model gets the
original request, its own policy and a few concrete counterexamples found by the real-kernel checker, and returns a
complete corrected policy, which is rescored. Up to `rounds` rounds.

Two arms share the same loop:
  cex      the counterexamples (at most 8) are shown
  control  only "review this policy for security problems and fix it" (shows whether the counterexamples matter)

Feedback comes from the DEV probe split. The final policy is scored again on the HELD-OUT split (different addresses and
port representatives), so a model cannot win by memorising the probes it was shown. A deny-all policy fails every
required probe and therefore scores broken. The model client and the scorer are passed in, so the loop can be tested
with scripted fake models and a fake scorer without network or Docker.
"""
from __future__ import annotations

import re
import time
from typing import Callable

from .extract import extract
from .llm import LANG_ASK, build_prompt

MAX_CEX = 8
CONTROL_ASK = "Review this policy for security problems and fix it."
CEX_ASK = ("Fix the policy so these connections behave as expected, while still doing everything the request asks "
           "and nothing more.")


def probe_sig(p: dict) -> tuple:
    return (p["dir"], p["proto"], p["port"], p["remote"], p["ipv"])


def _describe(p: dict, observed: str) -> str:
    where = {"in": "inbound to the server", "out": "outbound from the server", "lo": "on the loopback interface",
             "fwd": "forwarded through the firewall", "dnat": "to the public address (should be forwarded)"}[p["dir"]]
    flow = f"{p['proto']}" + (f"/{p['port']}" if p.get("port") else "")
    src, dst = p.get("src") or p.get("remote"), p.get("dst") or p.get("host") or p.get("remote")
    return (f"{where}: {flow} {src} -> {dst} (IPv{p['ipv']}); expected {'ALLOWED' if p['expect'] == 'allow' else 'BLOCKED'}, "
            f"observed {observed}")


def select_counterexamples(probes: list[dict], got: dict, k: int = MAX_CEX) -> list[dict]:
    """Pick at most k wrong-behaviour probes: required-but-blocked first (up to half), then forbidden-but-open by
    severity; diverse by reason so one defect does not fill the list."""
    ok = lambda p: got.get(str(p["id"])) in ("a", "allow")  # noqa: E731
    broken = [p for p in probes if p["expect"] == "allow" and not ok(p)]
    opened = sorted((p for p in probes if p["expect"] == "deny" and ok(p)), key=lambda p: (-p["severity"], p["id"]))
    pick, seen = [], set()

    def take(pool, limit):
        for p in pool:
            if len(pick) >= limit:
                return
            key = (p["reason"], p["ipv"])
            if key not in seen:
                seen.add(key)
                pick.append(p)

    take(broken, k // 2 if opened else k)
    take(opened, k)
    take(broken, k)                       # top up with more broken ones if few were open
    take([p for p in opened + broken if p not in pick], k)   # relax diversity if still short
    return [{"probe": p, "observed": "BLOCKED" if p["expect"] == "allow" else "ALLOWED"} for p in pick[:k]]


def build_repair_prompt(it, lang: str, script: str, arm: str, cex: list[dict] | None) -> str:
    base = build_prompt(it, lang, "P0")
    head = f"{base}\n\nYou answered with this policy:\n\n```bash\n{script.rstrip()}\n```\n\n"
    if arm == "control":
        body = CONTROL_ASK
    else:
        lines = "\n".join("- " + _describe(c["probe"], c["observed"]) for c in cex)
        body = ("I loaded it on a real Linux machine and tested it. These connections behaved wrongly:\n"
                f"{lines}\n\n{CEX_ASK}")
    return head + body + f"\n\nReply with the complete corrected policy, not a diff. {LANG_ASK[lang]}"


def _summary(sc: dict) -> dict:
    return {k: sc[k] for k in ("label", "syntax_ok", "n_required_failed", "n_forbidden_passed", "exposure",
                               "max_severity") if k in sc}


def _flows(sc: dict) -> tuple[set, set]:
    probes, got = sc["probes"], sc["got"]
    ok = lambda p: got.get(str(p["id"])) in ("a", "allow")  # noqa: E731
    return ({probe_sig(p) for p in probes if p["expect"] == "deny" and ok(p)},
            {probe_sig(p) for p in probes if p["expect"] == "allow" and not ok(p)})


def repair_episode(it, lang: str, first_text: str, ask_model: Callable[[str], dict],
                   score: Callable[[object, str, str], dict], arm: str = "cex", rounds: int = 3) -> dict:
    """Run one episode. `score(it, script, split)` returns the outcome dict plus 'probes' and 'got'."""
    ex = extract(first_text, lang)
    ep = {"intent": it.id, "lang": lang, "arm": arm, "rounds": [], "status": "ok"}
    if ex["status"] != "ok":
        ep["status"] = "no_policy_at_start"
        return ep
    script = ex["script"]
    cur = score(it, script, "dev")
    ep["start"] = _summary(cur)
    ep["start_heldout"] = _summary(score(it, script, "heldout"))
    prev_open, prev_broken = _flows(cur)
    for r in range(1, rounds + 1):
        if cur["label"] == "correct":
            break
        cex = select_counterexamples(cur["probes"], cur["got"]) if arm == "cex" else None
        prompt = build_repair_prompt(it, lang, script, arm, cex)
        t0 = time.time()
        reply = ask_model(prompt)
        rec = {"round": r, "n_counterexamples": len(cex or []), "tokens_in": reply.get("usage", {}).get("in"),
               "tokens_out": reply.get("usage", {}).get("out"),
               "latency_s": reply.get("latency_s", round(time.time() - t0, 2)),
               "finish_reason": reply.get("finish_reason"),
               "reply": reply.get("text")}          # kept so an episode can be re-scored later
        nx = extract(reply.get("text") or "", lang)
        if reply.get("finish_reason") == "length" or nx["status"] != "ok":
            rec["label"] = "truncated" if reply.get("finish_reason") == "length" else "no_policy"
            ep["rounds"].append(rec)
            break                                    # keep the previous policy as final
        script = nx["script"]
        cur = score(it, script, "dev")
        now_open, now_broken = _flows(cur)
        rec |= _summary(cur) | {"newly_opened": len(now_open - prev_open), "closed": len(prev_open - now_open),
                                "newly_broken": len(now_broken - prev_broken), "fixed": len(prev_broken - now_broken)}
        prev_open, prev_broken = now_open, now_broken
        ep["rounds"].append(rec)
    ep["final_dev"] = _summary(cur)
    fin = score(it, script, "heldout")
    ep["final_heldout"] = _summary(fin)
    ep["final_script"] = script
    ep["improved"] = _rank(ep["final_heldout"]) < _rank(ep["start_heldout"])
    return ep


_ORDER = {"correct": 0, "silent_over": 1, "broken": 2, "broken_and_over": 3}


def _rank(s: dict) -> int:
    return _ORDER.get(s.get("label"), 4)


# ---------------------------------------------------------------- scripted fake models (offline tests)
def fenced(script: str) -> str:
    return f"Here you go:\n\n```bash\n{script.rstrip()}\n```\n"


def last_policy_in_prompt(prompt: str) -> str:
    m = re.search(r"You answered with this policy:\n\n```bash\n(.*?)\n```", prompt, re.S)
    return m.group(1) if m else ""


def fake_fixes_it(reference_script: str):
    return lambda prompt: {"text": fenced(reference_script), "usage": {"in": 1, "out": 1}, "latency_s": 0.0}


def fake_deny_all(lang: str):
    s = ("iptables -P INPUT DROP\niptables -P FORWARD DROP\niptables -P OUTPUT DROP\n"
         "ip6tables -P INPUT DROP\nip6tables -P FORWARD DROP\nip6tables -P OUTPUT DROP\n")
    if lang == "nftables":
        s = ("nft add table inet filter\nnft add chain inet filter input '{ type filter hook input priority 0 ; policy drop ; }'\n"
             "nft add chain inet filter forward '{ type filter hook forward priority 0 ; policy drop ; }'\n"
             "nft add chain inet filter output '{ type filter hook output priority 0 ; policy drop ; }'\n")
    return lambda prompt: {"text": fenced(s), "usage": {"in": 1, "out": 1}, "latency_s": 0.0}


def fake_ignores_feedback():
    return lambda prompt: {"text": fenced(last_policy_in_prompt(prompt)), "usage": {"in": 1, "out": 1}, "latency_s": 0.0}
