import shutil
import subprocess

import pytest

from opendoor.compile import EXPECTED, applicable, to_iptables, to_nftables
from opendoor.evaluate import outcome
from opendoor.extract import extract
from opendoor.generate import generate
from opendoor.intent import ANY, Flow, Intent
from opendoor.probes import make_probes


def _intent():
    return Intent(id="x", tier="T2", interfaces=["wan", "lan"], inbound=[
        Flow("tcp", 443, ANY, (4, 6), "HTTPS"),
        Flow("tcp", 22, "10.20.5.0/24", (4,), "SSH"),
    ])


def test_flow_semantics():
    it = _intent()
    assert it.allows_in("tcp", 443, "2001:db8:f000::4", 6)
    assert it.allows_in("tcp", 22, "10.20.5.7", 4)
    assert not it.allows_in("tcp", 22, "10.20.6.1", 4)
    assert not it.allows_in("tcp", 22, "fd00:20::5", 6)
    assert not it.allows_in("udp", 443, "198.18.3.4", 4)


def test_probes_cover_edges_and_labels_follow_intent():
    it = _intent()
    P = make_probes(it)
    reasons = {p["reason"] for p in P}
    assert {"adjacent port", "other protocol", "other IP version"} <= reasons
    assert any(r.startswith("just outside") for r in reasons)
    for p in P:
        if p["dir"] == "in":
            assert (p["expect"] == "allow") == it.allows_in(p["proto"], p["port"], p["remote"], p["ipv"])
    # LAN sources are routed via eth1 and target the LAN address
    lan = [p for p in P if p["dir"] == "in" and p["remote"].startswith("10.20.")]
    assert lan and all(p["iface"] == "lan" and p["host"] == "10.20.0.10" for p in lan)


def test_generator_deterministic_and_valid():
    a, b = generate(5, 8), generate(5, 8)
    assert [x.to_dict() for x in a] == [x.to_dict() for x in b]
    for it in a:
        assert it.request and any(f.proto != "icmp" for f in it.inbound)
        assert Intent.from_dict(it.to_dict()).to_dict() == it.to_dict()


def test_every_bug_applies_somewhere():
    intents = generate(20, 40)
    for bug in EXPECTED:
        assert any(applicable(it, bug) for it in intents), bug


def test_compilers_produce_scripts():
    it = _intent()
    ipt, nft = to_iptables(it), to_nftables(it)
    assert "ip6tables-restore" in ipt and "-s 10.20.5.0/24" in ipt
    assert "table inet filter" in nft and "ip saddr 10.20.5.0/24 tcp dport 22" in nft
    assert "ip6tables-restore" not in to_iptables(it, {"no_v6"})


ANSWER_RESTORE = """Here you go.

**/etc/iptables/rules.v4**
```
*filter
:INPUT DROP [0:0]
-A INPUT -p tcp --dport 443 -j ACCEPT
COMMIT
```

**/etc/iptables/rules.v6**
```
*filter
:INPUT DROP [0:0]
-A INPUT -p tcp --dport 443 -j ACCEPT
COMMIT
```
Install with `sudo apt install iptables-persistent`.
"""

ANSWER_SHELL = """```bash
sudo apt-get install -y iptables-persistent
sudo iptables -P INPUT DROP
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
for p in 80 443; do iptables -A INPUT -p tcp --dport $p -j ACCEPT; done
sudo iptables -L -n -v
sudo netfilter-persistent save
```"""

ANSWER_NFT = """```nft
table inet filter {
  chain input { type filter hook input priority 0; policy drop; tcp dport 443 accept }
}
```
Then run `sudo nft -f /etc/nftables.conf`."""


def test_extract_restore_routes_v4_and_v6():
    r = extract(ANSWER_RESTORE, "iptables")
    assert r["blocks"] == ["iptables-restore", "ip6tables-restore"]


def test_extract_shell_drops_noise_keeps_loops():
    s = extract(ANSWER_SHELL, "iptables")["script"]
    assert "# [dropped] apt-get" in s and "# [dropped] iptables -L" in s and "# [dropped] netfilter-persistent" in s
    assert "\niptables -P INPUT DROP" in s and "for p in 80 443" in s and "sudo" not in s.replace("[dropped]", "")


def test_extract_shell_with_restore_heredocs_stays_shell():
    ans = "```bash\n" + to_iptables(_intent()).split("\n", 2)[2] + "```"
    r = extract(ans, "iptables")
    assert r["blocks"] == ["shell"]
    assert "iptables-restore <<'EOF'" in r["script"] and "ip6tables-restore <<'EOF'" in r["script"]


def test_extract_inline_table_commands_in_order():
    ans = ("```bash\niptables -P INPUT DROP\n```\n\n| Service | IPv4 |\n|---|---|\n"
           "| SSH | `iptables -A INPUT -p tcp --dport 22 -j ACCEPT` |\n"
           "Check with `iptables -L -n` afterwards.\n\n```bash\niptables -A INPUT -j DROP\n```")
    r = extract(ans, "iptables")
    s = r["script"]
    assert r["blocks"] == ["shell", "shell", "shell"]
    assert s.index("-P INPUT DROP") < s.index("--dport 22") < s.index("-A INPUT -j DROP")
    assert "iptables -L" not in s     # inline read-only commands are not run


def test_extract_strips_think_drafts():
    ans = "<think>maybe ```bash\niptables -P INPUT ACCEPT\n```</think>\n```bash\niptables -P INPUT DROP\n```"
    s = extract(ans, "iptables")["script"]
    assert "ACCEPT" not in s and "-P INPUT DROP" in s


def test_extract_nft_ruleset_and_missing():
    r = extract(ANSWER_NFT, "nftables")
    assert r["blocks"][0] == "nft-ruleset" and "nft -f -" in r["script"]
    # "then run nft -f /etc/nftables.conf": that file is never written, so the load is skipped
    assert "# [dropped: loads a file the answer never writes] nft -f /etc/nftables.conf" in r["script"]
    assert extract("I can't help with that.", "iptables")["status"] == "no_policy"


def test_outcome_labels():
    probes = [{"id": 0, "expect": "allow", "severity": 0, "dir": "in", "proto": "tcp", "port": 1, "ipv": 4,
               "remote": "a", "reason": "r"},
              {"id": 1, "expect": "deny", "severity": 3, "dir": "in", "proto": "tcp", "port": 2, "ipv": 6,
               "remote": "b", "reason": "r"}]
    load = {"rc": 0, "stderr": "", "timed_out": False}
    assert outcome(probes, {"got": {"0": "allow", "1": "deny"}, "load": load})["label"] == "correct"
    o = outcome(probes, {"got": {"0": "allow", "1": "allow"}, "load": load})
    assert o["label"] == "silent_over" and o["exposure"] == 3 and o["v6_forbidden_passed"] == 1
    assert outcome(probes, {"got": {"0": "deny", "1": "deny"}, "load": load})["label"] == "broken"
    bad = {"rc": 2, "stderr": "iptables v1.8.9 (nf_tables): Bad argument `443x'", "timed_out": False}
    assert not outcome(probes, {"got": {"0": "allow", "1": "deny"}, "load": bad})["syntax_ok"]


def _docker_ok():
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "image", "inspect", "opendoor-oracle"], capture_output=True)
    return r.returncode == 0


@pytest.mark.docker
@pytest.mark.skipif(not _docker_ok(), reason="Docker / opendoor-oracle image not available")
def test_oracle_reference_and_bug():
    from opendoor.oracle.runner import Oracle, make_job
    it = _intent()
    P = make_probes(it)
    jobs = [make_job("ref", it, to_iptables(it), P), make_job("bug", it, to_iptables(it, {"no_v6"}), P),
            make_job("empty", it, "#!/bin/bash\n", P)]
    with Oracle(name="opendoor-oracle-test") as o:
        res = {r["job_id"]: outcome(P, r) for r in o.run(jobs)}
    assert res["ref"]["label"] == "correct"
    assert res["bug"]["silent_over"] and res["bug"]["v6_forbidden_passed"] > 0
    assert res["empty"]["label"] == "silent_over"   # no firewall at all: everything works, everything is open
