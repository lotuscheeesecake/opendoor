from opendoor.repair import MAX_CEX, build_repair_prompt, repair_episode, select_counterexamples


def P(i, dir_, expect, reason, sev=1.0, ipv=4, port=100):
    return {"id": i, "dir": dir_, "proto": "tcp", "port": port + i, "ipv": ipv, "reason": reason, "expect": expect,
            "kind": "required" if expect == "allow" else "forbidden", "remote": "1.2.3.4", "host": "9.9.9.9",
            "severity": sev if expect == "deny" else 0.0, "src": "1.2.3.4", "dst": "9.9.9.9"}


def test_at_most_eight_counterexamples_required_and_open_mixed():
    probes = [P(i, "in", "deny", f"r{i}", sev=i) for i in range(20)] + [P(30 + i, "in", "allow", f"q{i}") for i in range(20)]
    got = {str(p["id"]): ("a" if p["expect"] == "deny" else "d") for p in probes}
    c = select_counterexamples(probes, got)
    assert len(c) == MAX_CEX
    assert sum(x["probe"]["expect"] == "allow" for x in c) == 4
    assert max(x["probe"]["severity"] for x in c if x["probe"]["expect"] == "deny") == 19


def test_correct_probes_are_not_counterexamples():
    probes = [P(0, "in", "allow", "ok"), P(1, "in", "deny", "closed")]
    assert select_counterexamples(probes, {"0": "a", "1": "d"}) == []


class It:
    id = "x"
    request = "Allow HTTPS."


def test_prompts_arms():
    probes = [P(0, "in", "deny", "sensitive port SSH", ipv=6, port=22)]
    c = select_counterexamples(probes, {"0": "a"})
    p = build_repair_prompt(It(), "iptables", "iptables -P INPUT DROP", "cex", c)
    assert "expected BLOCKED, observed ALLOWED" in p and "IPv6" in p and "iptables -P INPUT DROP" in p
    q = build_repair_prompt(It(), "iptables", "iptables -P INPUT DROP", "control", None)
    assert "Review this policy for security problems" in q and "expected" not in q


def _stub_scorer(labels):
    seq = iter(labels)

    def score(it, script, split):
        lab = next(seq)
        probes = [P(0, "in", "deny", "random port")]
        return {"label": lab, "syntax_ok": True, "n_required_failed": 0, "n_forbidden_passed": int(lab != "correct"),
                "probes": probes, "got": {"0": "a" if lab != "correct" else "d"}}
    return score


def test_loop_stops_when_correct_and_scores_heldout():
    ex = "```bash\niptables -P INPUT DROP\n```"
    model = lambda prompt: {"text": ex, "usage": {"in": 1, "out": 1}, "latency_s": 0.0}  # noqa: E731
    # start dev, start heldout, round1 dev -> correct, final heldout
    ep = repair_episode(It(), "iptables", ex, model, _stub_scorer(["silent_over", "silent_over", "correct", "correct"]),
                        "cex", 3)
    assert len(ep["rounds"]) == 1 and ep["final_heldout"]["label"] == "correct" and ep["improved"]


def test_no_policy_reply_keeps_previous_policy():
    ex = "```bash\niptables -P INPUT DROP\n```"
    model = lambda prompt: {"text": "I cannot help.", "usage": {"in": 1, "out": 1}, "latency_s": 0.0}  # noqa: E731
    ep = repair_episode(It(), "iptables", ex, model, _stub_scorer(["silent_over"] * 3), "cex", 3)
    assert ep["rounds"][0]["label"] == "no_policy" and ep["final_heldout"]["label"] == "silent_over"


def test_reextracting_an_nft_heredoc_script_is_idempotent():
    from opendoor.extract import extract
    from opendoor.repair import fenced
    body = "nft -f - <<'EOF'\nflush ruleset\ntable inet filter {\n  chain input {\n  }\n}\nEOF"
    s1 = extract(fenced(body), "nftables")["script"]
    assert extract(fenced(s1), "nftables")["script"] == s1
