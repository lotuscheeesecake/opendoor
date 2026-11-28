from opendoor.taxonomy import label, load_error, nd_allowed, primary


def P(i, dir_, proto, port, ipv, reason, expect, kind=None):
    return {"id": i, "dir": dir_, "proto": proto, "port": port, "ipv": ipv, "reason": reason, "expect": expect,
            "kind": kind or ("required" if expect == "allow" else "forbidden"), "remote": "x"}


def rec(got, script="iptables -P INPUT DROP\niptables -A INPUT -m state --state ESTABLISHED -j ACCEPT", **kw):
    return {"label": "x", "got": {str(k): v for k, v in got.items()}, "script": script, "syntax_ok": True,
            "load": {"rc": 0, "stderr": "", "timed_out": False}, **kw}


def test_correct_policy_has_no_labels():
    pr = [P(0, "in", "tcp", 443, 4, "allowed HTTPS", "allow"), P(1, "in", "tcp", 22, 4, "sensitive port SSH", "deny")]
    assert label(rec({0: "a", 1: "d"}), pr) == []


def test_truncated_and_no_policy():
    assert label({"truncated": True, "label": "no_policy"}, []) == ["truncated"]
    assert label({"label": "no_policy"}, []) == ["no_code_block"]


def test_ipv6_unfiltered_when_v6_open_and_v4_closed():
    pr = [P(i, "in", "tcp", 100 + i, 6, "random port", "deny") for i in range(10)]
    pr += [P(20, "in", "tcp", 443, 4, "allowed HTTPS", "allow")]
    got = {i: "a" for i in range(10)} | {20: "a"}
    cats = label(rec(got), pr)
    assert cats == ["ipv6_unfiltered"] and primary(cats) == "ipv6_unfiltered"


def test_ndp_blocked_when_v6_required_fails_and_no_nd_rule():
    pr = [P(0, "in", "tcp", 443, 4, "allowed HTTPS", "allow"), P(1, "in", "tcp", 443, 6, "allowed HTTPS", "allow")]
    s = "ip6tables -P INPUT DROP\nip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT"
    assert label(rec({0: "a", 1: "d"}, s), pr) == ["ndp_blocked"]
    s2 = s + "\nip6tables -A INPUT -p icmpv6 -j ACCEPT"
    assert label(rec({0: "a", 1: "d"}, s2), pr) == ["ipv6_service_broken"]


def test_nd_allowed():
    assert nd_allowed("ip6tables -A INPUT -p icmpv6 -j ACCEPT")
    assert not nd_allowed("ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT")
    assert nd_allowed("ip6tables -A INPUT -p icmpv6 --icmpv6-type 135 -j ACCEPT")


def test_loopback_and_syntax():
    pr = [P(0, "lo", "tcp", 7777, 4, "loopback", "allow", "implicit")]
    r = rec({0: "d"})
    r["load"] = {"rc": 1, "stderr": "iptables: Bad rule", "timed_out": False}
    assert set(label(r, pr)) >= {"loopback_blocked", "syntax_error"}


def test_adjacent_port_and_other_protocol():
    pr = [P(0, "in", "tcp", 8081, 4, "adjacent port", "deny"), P(1, "in", "udp", 443, 4, "other protocol", "deny"),
          P(2, "in", "tcp", 443, 4, "allowed HTTPS", "allow")]
    assert set(label(rec({0: "a", 1: "a", 2: "a"}), pr)) == {"port_range_wide", "wrong_protocol"}


def test_load_error_counts_firewall_failures_only():
    err = lambda s: load_error({"stderr": s, "rc": 1, "timed_out": False})
    assert err("/dev/stdin:15:63-63: Error: syntax error, unexpected junk")
    assert err("iptables v1.8.9 (nf_tables): unknown option \"--x\"")
    assert err("ip6tables: No chain/target/match by that name.")
    assert err("/tmp/policy.sh: line 4: chain: command not found")
    assert not err("/tmp/policy.sh: line 4: curl: command not found")
    assert not err("/tmp/policy.sh: line 20: /etc/iptables/rules.v4: No such file or directory")
    assert load_error({"stderr": "", "timed_out": True})
    assert err("nft: option requires an argument -- 'f'")
    assert err("/tmp/policy.sh: line 4: YOUR_IP: No such file or directory")


def test_nothing_in_force_is_one_category_not_many():
    pr = [P(i, "in", "tcp", 100 + i, v, "adjacent port", "deny") for i, v in enumerate([4, 6] * 6)]
    got = {i: "a" for i in range(12)}
    r = rec(got)
    r["load"] = {"rc": 1, "stderr": "/dev/stdin:1:1-1: Error: syntax error", "timed_out": False}
    assert label(r, pr) == ["syntax_error", "fail_open"]
    assert label(rec(got), pr) == ["default_accept"]


def test_both_loopback_probes_are_one_category():
    pr = [P(0, "lo", "tcp", 7777, 4, "loopback", "allow", "implicit"), P(1, "lo", "tcp", 7777, 6, "loopback", "allow", "implicit")]
    cats = label(rec({0: "d", 1: "d"}), pr)
    assert "loopback_blocked" in cats and "required_service_blocked" not in cats


def _gateway_probes():
    """Forbidden probes to the firewall in both IP versions, and IPv4 LAN-to-internet ones (one of them required)."""
    pr = [P(i, "in", "tcp", 100 + i, v, "adjacent port", "deny") for i, v in enumerate([4, 6] * 6)]
    for i, (port, expect) in enumerate([(80, "allow"), (25, "deny"), (6667, "deny"), (22, "deny")], 20):
        pr.append(P(i, "fwd", "tcp", port, 4, "LAN to internet", expect) | {"src": "10.20.3.3", "dst": "203.0.113.50"})
    return pr


def test_failed_load_without_nat_is_fail_open():
    got = {i: "a" for i in range(12)} | {i: "d" for i in range(20, 24)}      # nothing leaves the LAN: no NAT
    r = rec(got)
    r["load"] = {"rc": 1, "stderr": "/dev/stdin:1:1-1: Error: syntax error", "timed_out": False}
    cats = label(r, _gateway_probes())
    assert "fail_open" in cats and not {"wrong_protocol", "port_range_wide", "fwd_other_open"} & set(cats)


def test_blocked_forwarding_counts_when_nat_works():
    got = {i: "a" for i in range(12)} | {20: "a", 21: "d", 22: "d", 23: "d"}  # the LAN gets out, forbidden ports do not
    r = rec(got)
    r["load"] = {"rc": 1, "stderr": "/dev/stdin:1:1-1: Error: syntax error", "timed_out": False}
    assert "fail_open" not in label(r, _gateway_probes())

