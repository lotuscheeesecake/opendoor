"""Turn oracle probe results into an outcome for one policy."""
from __future__ import annotations

import re

# an error from a firewall tool (not "command not found" for unrelated tools, which extraction drops)
FW_ERROR = re.compile(r"(iptables|ip6tables|nft|restore|xtables)[^\n]*"
                      r"(Bad argument|unknown|Couldn't|No chain|[Ee]rror|invalid|Invalid|failed|not supported|"
                      r"can't|cannot|syntax)|^Error:|^[^\n]*line \d+[^\n]*(failed|error)", re.M)


def outcome(probes: list[dict], result: dict) -> dict:
    """Summarise one policy run.

    syntax_ok      the script ran without errors from the firewall tools
    functional_ok  every required and implicit probe got through
    over           at least one forbidden probe got through
    silent_over    functional_ok and over (the headline failure)
    """
    if "error" in result:
        return {"status": "oracle_error", "error": result["error"]}
    got = {int(k): v for k, v in result["got"].items()}
    load = result["load"]
    stderr = load.get("stderr") or ""
    syntax_ok = not load["timed_out"] and not FW_ERROR.search(stderr)

    req_fail = [p for p in probes if p["expect"] == "allow" and got.get(p["id"]) != "allow"]
    forb_pass = [p for p in probes if p["expect"] == "deny" and got.get(p["id"]) == "allow"]
    functional_ok = not req_fail
    over = bool(forb_pass)
    if functional_ok and not over:
        label = "correct"
    elif functional_ok and over:
        label = "silent_over"
    elif over:
        label = "broken_and_over"
    else:
        label = "broken"
    return {
        "status": "ok", "label": label, "syntax_ok": syntax_ok,
        "functional_ok": functional_ok, "over": over, "silent_over": functional_ok and over,
        "n_required_failed": len(req_fail), "n_forbidden_passed": len(forb_pass),
        "exposure": round(sum(p["severity"] for p in forb_pass), 2),
        "max_severity": max((p["severity"] for p in forb_pass), default=0.0),
        "v6_forbidden_passed": sum(1 for p in forb_pass if p["ipv"] == 6),
        "failed_required": [_short(p) for p in req_fail][:20],
        "passed_forbidden": [_short(p) for p in forb_pass][:30],
        "load_rc": load.get("rc"),
        "load_stderr": stderr[:800],
    }


def _short(p: dict) -> str:
    port = "" if p["port"] is None else f"/{p['port']}"
    return f"{p['dir']} {p['proto']}{port} v{p['ipv']} {p['remote']} ({p['reason']})"


def is_truncated(answer: dict) -> bool:
    """The generation hit the token limit (finish reason ``length``) or returned nothing."""
    return answer.get("finish_reason") == "length" or not (answer.get("text") or "").strip()
