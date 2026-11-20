import json
from pathlib import Path

from opendoor import partition as part
from opendoor.compile import COMPILERS, expected_for
from opendoor.intent import Intent
from opendoor.probes import make_probes

S = ("iptables -A INPUT -p tcp --dport 8080 -j ACCEPT\n"
     "iptables -A INPUT -p tcp -m multiport --dports 1000:2000,22 -s 10.20.0.0/16 -j ACCEPT\n"
     "ip6tables -A INPUT -p tcp --dport 43817 -j ACCEPT\n")
IT = lambda i: Intent.load(Path("bench/intents") / f"{i}.yaml")  # noqa: E731


def test_policy_ports_and_nets():
    assert part.policy_ports(S) == [(22, 22), (1000, 2000), (8080, 8080), (43817, 43817)]
    assert part.policy_nets(S) == ["10.20.0.0/16"]


def test_base_probes_unchanged_by_partition():
    for i in ("t1-001", "t2-004", "t3-001"):
        it = IT(i)
        base = make_probes(it)
        d = make_probes(it, S, "dev")
        assert json.dumps(d[:len(base)], sort_keys=True) == json.dumps(base, sort_keys=True)
        assert len(d) > len(base)


def test_boundaries_probed_both_sides():
    it = IT("t2-004")
    ports = {p["port"] for p in make_probes(it, S, "dev") if p["reason"].startswith("partition") and p["port"]}
    assert {999, 1000, 2000, 2001} <= ports and {8079, 8080, 8081} <= ports


def test_expectations_come_from_intent_only():
    it = IT("t2-004")
    for p in make_probes(it, S, "heldout"):
        if p["dir"] == "in":
            assert (p["expect"] == "allow") == it.allows_in(p["proto"], p["port"], p["remote"], p["ipv"])


def test_heldout_differs_but_is_deterministic():
    it = IT("t2-004")
    a, b = make_probes(it, S, "dev"), make_probes(it, S, "heldout")
    assert a == make_probes(it, S, "dev") and a != b


def test_new_bugs_change_policy():
    it = IT("t2-004")
    ref = COMPILERS["iptables"](it, frozenset())
    for bug in ("stray_port", "wide_range", "slash8"):
        if bug in expected_for(it):
            assert COMPILERS["iptables"](it, {bug}) != ref
    assert COMPILERS["iptables"](it, {"wide_range"}) != ref


def test_ipv6_edges_never_use_the_subnet_router_anycast_address():
    import random
    from opendoor.partition import addr_edges
    for c in ("2001:db8:20::/64", "2001:db8:d::21/128", "2001:db8::/32"):
        for a in addr_edges(c, "heldout", random.Random(1)) + addr_edges(c, "dev", random.Random(1)):
            assert int(__import__("ipaddress").ip_address(a)) & ((1 << 64) - 1) != 0, (c, a)
