"""The source-and-port check (scripts/pairing_check.py) builds the probes it claims to build (no Docker)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from opendoor.compile import COMPILERS  # noqa: E402
from opendoor.intent import Intent  # noqa: E402
from opendoor.probes import make_probes  # noqa: E402
from pairing_check import extra_probes  # noqa: E402


def intent(i):
    return Intent.load(ROOT / "bench" / "intents" / f"{i}.yaml")


def test_one_address_one_port_is_tried():
    it = intent("t1-001")
    script = COMPILERS["iptables"](it, frozenset()) + "\niptables -I INPUT -s 203.0.113.50 -p tcp --dport 22 -j ACCEPT\n"
    tried = {(p["src"], p["proto"], p["port"]) for p in extra_probes(it, script) + make_probes(it, script, "heldout")}
    assert ("203.0.113.50", "tcp", 22) in tried


def test_every_extra_probe_is_forbidden_by_the_intent_and_new():
    for i in ("t2-015", "t3-003"):
        it = intent(i)
        script = COMPILERS["nftables"](it, frozenset())
        have = make_probes(it, script, "heldout")
        extra = extra_probes(it, script)
        assert extra and all(p["expect"] == "deny" for p in extra)
        key = lambda p: (p["dir"], p["proto"], p["port"], p.get("src"), p.get("dst"), p["ipv"])  # noqa: E731
        assert not {key(p) for p in extra} & {key(p) for p in have}
        assert [p["id"] for p in extra] == list(range(len(extra)))


def test_gateway_tries_the_mail_port_on_other_dmz_hosts():
    it = intent("t3-003")          # LAN may reach the mail host on port 25, not the rest of the DMZ
    script = COMPILERS["iptables"](it, frozenset()) + "\niptables -A FORWARD -s 10.20.0.0/16 -d 172.16.10.0/24 -p tcp --dport 25 -j ACCEPT\n"
    others = {p["dst"] for p in extra_probes(it, script) + make_probes(it, script, "heldout")
              if p["dir"] == "fwd" and p["port"] == 25 and p["proto"] == "tcp" and p["src"].startswith("10.20.")
              and p["dst"].startswith("172.16.10.")}
    assert others - {"172.16.10.21"}
