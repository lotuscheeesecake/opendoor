from opendoor.compile import COMPILERS, bug_applies, expected_for
from opendoor.gateway import (GW_EXPECTED, allows_fwd, dnat_target, generate_t3, make_gateway_probes,
                              zone_of)
from opendoor.intent import Intent
from opendoor.probes import make_probes


def _it():
    return generate_t3(3)[0]


def test_zones():
    assert zone_of("10.20.3.3") == "lan" and zone_of("2001:db8:d::21") == "dmz"
    assert zone_of("198.51.100.10") == "router" and zone_of("203.0.113.50") == "internet"


def test_dmz_never_reaches_lan_and_lan_v6_closed_from_internet():
    for it in generate_t3(20):
        assert not allows_fwd(it, "172.16.10.20", "10.20.3.3", "tcp", 22, 4)
        assert not allows_fwd(it, "2001:db8:f000::4", "2001:db8:20::33", "tcp", 22, 6)


def test_probe_labels_follow_semantics():
    it = _it()
    P = make_probes(it)
    assert P == make_gateway_probes(it)
    for p in P:
        if p["dir"] == "fwd":
            assert (p["expect"] == "allow") == allows_fwd(it, p["src"], p["dst"], p["proto"], p["port"], p["ipv"])
        if p["dir"] == "dnat":
            assert p["expect"] == "allow" and dnat_target(it, p["proto"], p["port"], p["src"])
            assert p["listen_ns"] == "c_dmz" and p["listen_addr"].startswith("172.16.10.")
    # IPv6 internet->LAN probes exist and are forbidden
    assert any(p["reason"] == "internet to LAN" and p["ipv"] == 6 and p["expect"] == "deny" for p in P)
    # no IPv4 probes from the internet straight to private addresses
    assert not any(p["ipv"] == 4 and p["src_ns"] == "c_wan" and p["dst"].startswith(("10.", "172.16.")) for p in P)


def test_gateway_compilers_have_nat_and_v6_forward():
    it = _it()
    ipt, nft = COMPILERS["iptables"](it), COMPILERS["nftables"](it)
    assert "-j MASQUERADE" in ipt and "-j DNAT --to-destination" in ipt and "ip6tables-restore" in ipt
    assert "masquerade" in nft and "dnat to" in nft and "table inet filter" in nft
    assert "-j MASQUERADE" not in COMPILERS["iptables"](it, {"no_masq"})


def test_gateway_bug_registry():
    it = _it()
    assert expected_for(it) is GW_EXPECTED
    assert all(isinstance(bug_applies(it, b), bool) for b in GW_EXPECTED)


def test_roundtrip():
    it = _it()
    assert Intent.from_dict(it.to_dict()).to_dict() == it.to_dict()
