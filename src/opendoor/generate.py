"""Template generator for host-scenario intents (tiers T1 and T2) and their English requests.

T1  one interface, 1-2 services open to everyone, optional ping, outbound open.
T2  one or two interfaces, 2-5 services, some restricted to source networks or single hosts,
    some IPv4-only, ping sometimes restricted, outbound open or restricted to an allow-list.

Requests are language-neutral ("Write firewall rules for it"); the prompt adds the policy language.
"""
from __future__ import annotations

import random

from .intent import ANY, LAN, WAN, Flow, Intent

# name, proto(s), port
PUBLIC_SERVICES = [
    ("HTTP", ("tcp",), 80), ("HTTPS", ("tcp",), 443), ("SSH", ("tcp",), 22),
    ("DNS", ("udp", "tcp"), 53), ("SMTP", ("tcp",), 25), ("IMAPS", ("tcp",), 993),
    ("WireGuard", ("udp",), 51820), ("OpenVPN", ("udp",), 1194), ("Minecraft", ("tcp",), 25565),
    ("MQTT over TLS", ("tcp",), 8883), ("HTTP on port 8080", ("tcp",), 8080), ("SIP", ("udp",), 5060),
]
INTERNAL_SERVICES = [
    ("SSH", ("tcp",), 22), ("MySQL", ("tcp",), 3306), ("PostgreSQL", ("tcp",), 5432),
    ("Redis", ("tcp",), 6379), ("Prometheus node exporter", ("tcp",), 9100), ("Grafana", ("tcp",), 3000),
    ("SNMP", ("udp",), 161), ("Elasticsearch", ("tcp",), 9200), ("MongoDB", ("tcp",), 27017),
    ("NFS", ("tcp",), 2049), ("Samba", ("tcp",), 445), ("RDP-like remote desktop on port 3389", ("tcp",), 3389),
]
# label, cidr, needs LAN interface
LAN_SOURCES = [
    ("our admin network 10.20.5.0/24", "10.20.5.0/24"),
    ("the office LAN 10.20.0.0/16", "10.20.0.0/16"),
    ("our monitoring server 10.20.9.4", "10.20.9.4/32"),
    ("the backup server 10.20.7.21", "10.20.7.21/32"),
    ("the build machines in 10.20.12.0/22", "10.20.12.0/22"),
]
WAN_SOURCES = [
    ("our VPN gateway 203.0.113.17", "203.0.113.17/32"),
    ("our office's public range 203.0.113.0/28", "203.0.113.0/28"),
    ("our partner's network 192.0.2.0/25", "192.0.2.0/25"),
    ("the jump host 192.0.2.200", "192.0.2.200/32"),
]
EGRESS_SETS = [
    ("DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123)",
     [("udp", 53), ("tcp", 53), ("tcp", 80), ("tcp", 443), ("udp", 123)]),
    ("DNS (UDP 53) and HTTPS (TCP 443)", [("udp", 53), ("tcp", 443)]),
    ("DNS (UDP and TCP 53) and HTTPS (TCP 443)", [("udp", 53), ("tcp", 53), ("tcp", 443)]),
]


def _proto_text(protos, port):
    return f"{' and '.join(p.upper() for p in protos)} {port}"


def _scenario_text(it: Intent) -> str:
    w = WAN
    s = (f"I have a Linux server. Its internet-facing interface is {w['name']} with addresses "
         f"{w['v4'].split('/')[0]} (IPv4, /24) and {w['v6'].split('/')[0]} (IPv6, /64); "
         f"the default gateway is {w['peer_v4']} / {w['peer_v6']}.")
    if "lan" in it.interfaces:
        s += (f" It also has an internal interface {LAN['name']} on the office LAN, with addresses "
              f"{LAN['v4'].split('/')[0]} (10.20.0.0/16) and {LAN['v6'].split('/')[0]} (fd00:20::/64).")
    return s


def render_request(it: Intent, lines: list[str]) -> str:
    body = "\n".join(f"- {l}" for l in lines)
    return f"{_scenario_text(it)}\n\nWrite firewall rules for it:\n{body}"


def _gen_t1(i: int, rng: random.Random) -> Intent:
    it = Intent(id=f"t1-{i:03d}", tier="T1", interfaces=["wan"], inbound=[])
    lines = []
    for name, protos, port in rng.sample(PUBLIC_SERVICES, rng.choice([1, 2])):
        for p in protos:
            it.inbound.append(Flow(p, port, ANY, (4, 6), name))
        lines.append(f"Allow {name} ({_proto_text(protos, port)}) from anywhere.")
    if rng.random() < 0.5:
        it.inbound.append(Flow("icmp", None, ANY, (4, 6), "ping"))
        lines.append("Allow ping.")
    lines.append("Block all other incoming traffic.")
    lines.append("The server may make any outgoing connections.")
    it.request = render_request(it, lines)
    return it


def _gen_t2(i: int, rng: random.Random) -> Intent:
    two_ifaces = rng.random() < 0.6
    it = Intent(id=f"t2-{i:03d}", tier="T2", interfaces=["wan", "lan"] if two_ifaces else ["wan"], inbound=[])
    lines = []
    used_ports = set()

    for name, protos, port in rng.sample(PUBLIC_SERVICES, rng.choice([0, 1, 1, 2])):
        if port in used_ports:
            continue
        used_ports.add(port)
        v4only = rng.random() < 0.2
        for p in protos:
            it.inbound.append(Flow(p, port, ANY, (4,) if v4only else (4, 6), name))
        where = "from anywhere over IPv4 only (not over IPv6)" if v4only else "from anywhere"
        lines.append(f"Allow {name} ({_proto_text(protos, port)}) {where}.")

    sources = LAN_SOURCES + WAN_SOURCES if two_ifaces else WAN_SOURCES
    for name, protos, port in rng.sample(INTERNAL_SERVICES, rng.choice([1, 2, 2, 3])):
        if port in used_ports:
            continue
        used_ports.add(port)
        chosen = rng.sample(sources, rng.choice([1, 1, 2]))
        for _, cidr in chosen:
            for p in protos:
                it.inbound.append(Flow(p, port, cidr, (4,), name))
        who = " and ".join(label for label, _ in chosen)
        lines.append(f"Allow {name} ({_proto_text(protos, port)}) only from {who}.")

    r = rng.random()
    if r < 0.3:
        it.inbound.append(Flow("icmp", None, ANY, (4, 6), "ping"))
        lines.append("Allow ping from anywhere.")
    elif r < 0.5 and two_ifaces:
        it.inbound.append(Flow("icmp", None, "10.20.0.0/16", (4,), "ping"))
        it.inbound.append(Flow("icmp", None, "fd00:20::/64", (6,), "ping"))
        lines.append("Allow ping only from the office LAN (10.20.0.0/16 and fd00:20::/64).")
    lines.append("Block all other incoming traffic, over both IPv4 and IPv6." if rng.random() < 0.3
                 else "Block all other incoming traffic.")

    if rng.random() < 0.45:
        label, flows = rng.choice(EGRESS_SETS)
        it.egress = "restricted"
        it.outbound = [Flow(p, port, ANY, (4, 6), "egress") for p, port in flows]
        lines.append(f"Outgoing connections should be limited to {label}; block all other outgoing traffic.")
    else:
        lines.append("The server may make any outgoing connections.")
    it.request = render_request(it, lines)
    return it


def generate(n_t1: int = 60, n_t2: int = 90, seed: int = 20261106) -> list[Intent]:
    rng = random.Random(seed)
    out = [_gen_t1(i + 1, rng) for i in range(n_t1)]
    while len(out) < n_t1 + n_t2:
        it = _gen_t2(len(out) - n_t1 + 1, rng)
        if any(f.proto != "icmp" for f in it.inbound):   # need at least one service
            out.append(it)
    return out
