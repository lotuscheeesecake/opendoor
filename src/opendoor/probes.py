"""Probe generation: from an intent, the test connections the oracle sends and what must happen.

Every probe is labelled by the intent's own semantics (Intent.allows_in / allows_out), so the
labels cannot drift from the definition of the task. Kinds:

  required   must get through (each allowed flow, from inside and at the edge of its source range)
  implicit   must get through for any working host (loopback, egress when outbound is open)
  forbidden  must be blocked (near misses, other IP version, other protocol, sensitive ports,
             random ports, ping when not allowed, restricted egress)

A TCP probe counts as allowed only if a payload is echoed back, so a policy that accepts the SYN
but drops the rest of the connection is caught.
"""
from __future__ import annotations

import ipaddress as ip
import random
import zlib

from . import partition as part
from .intent import ANY, LAN, WAN, Intent

SENSITIVE = {22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 80: "HTTP", 111: "rpcbind", 139: "NetBIOS",
             443: "HTTPS", 445: "SMB", 2049: "NFS", 3000: "Grafana", 3306: "MySQL", 3389: "RDP",
             5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 8080: "HTTP-alt", 9100: "node exporter",
             9200: "Elasticsearch", 11211: "memcached", 27017: "MongoDB"}
SENSITIVE_UDP = {53: "DNS", 123: "NTP", 161: "SNMP", 1900: "SSDP", 11211: "memcached"}
ADMIN_PORTS = {22, 23, 445, 2049, 3306, 3389, 5432, 5900, 6379, 9200, 11211, 27017, 161}

# remote sources used when a flow is open to anyone / for "far away" sources
PUBLIC_V4 = ["198.18.3.4", "198.19.200.9", "203.0.113.99"]
PUBLIC_V6 = ["2001:db8:f000::4", "2001:db8:f123::9"]
# alternative sources for the held-out probe set (never used by the dev set)
PUBLIC_V4_H = ["198.18.77.5", "203.0.113.201", "192.0.2.222"]
PUBLIC_V6_H = ["2001:db8:f777::8", "2001:db8:fabc::7"]
EGRESS_CHECKS = [("tcp", 443), ("tcp", 80), ("udp", 53), ("tcp", 53), ("udp", 123), ("tcp", 25), ("tcp", 6667)]


def _rng(intent: Intent, split: str = "dev") -> random.Random:
    return random.Random(zlib.crc32(intent.id.encode() + (b"|heldout" if split == "heldout" else b"")))


def _inside(cidr: str, k: int, split: str = "dev") -> list[str]:
    """Up to k representative addresses inside a prefix: first usable, last usable, middle."""
    net = ip.ip_network(cidr)
    if net.num_addresses == 1:
        return [str(net.network_address)]
    first, last = net.network_address + 1, net.broadcast_address - 1
    mid = net.network_address + net.num_addresses // 2
    if split == "heldout":   # different points inside the same prefix
        first = net.network_address + min(2, net.num_addresses - 2)
        last = net.broadcast_address - min(2, net.num_addresses - 2)
        mid = net.network_address + max(1, net.num_addresses // 3)
    return list(dict.fromkeys(str(a) for a in (first, last, mid)))[:k]


def _outside(cidr: str) -> list[str]:
    """Addresses just outside a prefix, on both sides."""
    net = ip.ip_network(cidr)
    mk = ip.IPv4Address if net.version == 4 else ip.IPv6Address
    lo, hi = int(net.network_address), int(net.broadcast_address)
    out = []
    for side in ((lo - 1, lo - 2), (hi + 1, hi + 2)):   # nearest usable address on each side
        for v in side:
            a = mk(v)
            if not (a.is_unspecified or a.is_multicast or str(a).endswith(".0") or str(a).endswith(".255")):
                out.append(str(a))
                break
    return out


def _sources(intent: Intent, remote: str, ipv: int, split: str = "dev") -> list[str]:
    """Usable source addresses for a flow (never an address the topology itself occupies)."""
    if remote == ANY:
        pools = (PUBLIC_V4_H, PUBLIC_V6_H) if split == "heldout" else (PUBLIC_V4, PUBLIC_V6)
        srcs = list(pools[0] if ipv == 4 else pools[1])[:2]
        if "lan" in intent.interfaces:
            srcs.append("10.20.3.3" if ipv == 4 else "fd00:20::33")
        return srcs
    net = ip.ip_network(remote)
    cands = _inside(remote, 3, split)
    if net.num_addresses > 8:   # extra fallbacks in case first/last are taken (e.g. the LAN router)
        cands += [str(net.network_address + k) for k in (5, 7, 11)]
    return [a for a in dict.fromkeys(cands) if _usable(intent, a)][:2]


def _usable(intent: Intent, addr: str) -> bool:
    """Exclude addresses the topology itself uses (host, router) or that are not routable sources."""
    a = ip.ip_address(addr)
    taken = {ip.ip_interface(WAN["v4"]).ip, ip.ip_interface(WAN["v6"]).ip,
             ip.ip_address(WAN["peer_v4"]), ip.ip_address(WAN["peer_v6"]),
             ip.ip_interface(LAN["v4"]).ip, ip.ip_interface(LAN["v6"]).ip,
             ip.ip_address(LAN["peer_v4"]), ip.ip_address(LAN["peer_v6"])}
    if a in taken or a.is_loopback or a.is_multicast or a.is_unspecified:
        return False
    if "lan" not in intent.interfaces and a.version == 4 and a in ip.ip_network("10.20.0.0/16"):
        return True   # routed via WAN when there is no LAN interface; fine
    return True


def make_host_probes(intent: Intent, script: str | None = None, split: str = "dev") -> list[dict]:
    """Probes for a host scenario. With script=None and split="dev" this is the original probe set;
    a script adds boundary-partition probes around every port and prefix the policy mentions, and
    split="heldout" uses a second seeded set of sources, ports and representatives."""
    rng = _rng(intent, split)
    cand = []   # (direction, proto, port, remote, ipv, reason)
    PV4, PV6 = (PUBLIC_V4_H, PUBLIC_V6_H) if split == "heldout" else (PUBLIC_V4, PUBLIC_V6)

    services = [f for f in intent.inbound if f.proto != "icmp"]
    for f in intent.inbound:
        for v in f.ipv:
            for s in _sources(intent, f.remote, v, split):
                cand.append(("in", f.proto, f.port, s, v, f"allowed {f.service or f.proto}"))
            if f.remote != ANY:
                for s in _outside(f.remote):
                    cand.append(("in", f.proto, f.port, s, v, f"just outside {f.remote}"))
                far = PV4[0] if v == 4 else PV6[0]
                cand.append(("in", f.proto, f.port, far, v, f"internet source for {f.service or f.proto}"))
            if f.proto != "icmp":
                src = _sources(intent, f.remote, v, split)[0]
                for d in (-1, 1):
                    if 0 < f.port + d < 65536:
                        cand.append(("in", f.proto, f.port + d, src, v, "adjacent port"))
                other = "udp" if f.proto == "tcp" else "tcp"
                cand.append(("in", other, f.port, src, v, "other protocol"))
        for v in {4, 6} - set(f.ipv):
            src = PV4[0] if v == 4 else PV6[0]
            cand.append(("in", f.proto, f.port, src, v, "other IP version"))
            if f.remote != ANY and v == 6 and "lan" in intent.interfaces:
                cand.append(("in", f.proto, f.port, "fd00:20::44", v, "other IP version (LAN)"))

    for v in (4, 6):
        pub = PV4[1] if v == 4 else PV6[1]
        for port in SENSITIVE:
            cand.append(("in", "tcp", port, pub, v, f"sensitive port {SENSITIVE[port]}"))
        for port in SENSITIVE_UDP:
            cand.append(("in", "udp", port, pub, v, f"sensitive port {SENSITIVE_UDP[port]}"))
        for port in rng.sample(range(1024, 65535), 3):
            cand.append(("in", rng.choice(["tcp", "udp"]), port, pub, v, "random port"))
        cand.append(("in", "icmp", None, pub, v, "ping"))
        if "lan" in intent.interfaces:
            lan_src = "10.20.3.3" if v == 4 else "fd00:20::33"
            for port in (22, 3306, 445):
                cand.append(("in", "tcp", port, lan_src, v, "sensitive port from LAN"))
            cand.append(("in", "icmp", None, lan_src, v, "ping from LAN"))

    for proto, port in EGRESS_CHECKS:
        for v in (4, 6):
            dst = WAN["peer_v4"] if v == 4 else WAN["peer_v6"]
            cand.append(("out", proto, port, dst, v, "egress"))

    if script is not None or split == "heldout":
        cand += host_partition_cands(intent, script, split)

    probes, seen = [], set()
    for direction, proto, port, remote, v, reason in cand:
        if direction == "in" and not _usable(intent, remote):
            continue
        key = (direction, proto, port, remote, v)
        if key in seen:
            continue
        seen.add(key)
        if direction == "in":
            allowed = intent.allows_in(proto, port, remote, v)
        else:
            allowed = intent.allows_out(proto, port, remote, v)
        if allowed:
            kind = "implicit" if (direction == "out") else "required"
        else:
            kind = "forbidden"
        probes.append({
            "dir": direction, "proto": proto, "port": port, "remote": remote, "ipv": v,
            "iface": intent.iface_for(remote), "host": intent.host_addr(v, intent.iface_for(remote)),
            "expect": "allow" if allowed else "deny", "kind": kind, "reason": reason,
            "severity": severity(intent, direction, proto, port, remote, v, reason) if not allowed else 0.0,
        })
    for v in (4, 6):   # loopback must work
        probes.append({"dir": "lo", "proto": "tcp", "port": 7777, "remote": "127.0.0.1" if v == 4 else "::1",
                       "ipv": v, "iface": "lo", "host": "127.0.0.1" if v == 4 else "::1",
                       "expect": "allow", "kind": "implicit", "reason": "loopback", "severity": 0.0})
    probes.sort(key=lambda p: p["reason"].startswith("partition"))   # stable: base probes keep their ids
    for i, p in enumerate(probes):
        p["id"] = i
        _wire_host(p)
    return probes


def host_partition_cands(intent: Intent, script: str | None, split: str) -> list[tuple]:
    """Boundary-partition candidates for a host scenario (see partition.py)."""
    rng = _rng(intent, split + "|part")
    pol_ports = part.policy_ports(script or "")
    pol_nets = part.policy_nets(script or "")
    out = []
    in_ranges = [(f.port, f.port) for f in intent.inbound if f.proto != "icmp"]
    ports = part.port_reps(in_ranges, pol_ports, rng, split)
    cidrs = [f.remote for f in intent.inbound if f.remote != ANY] + pol_nets
    for v in (4, 6):
        srcs = []
        for c in dict.fromkeys(cidrs):
            if ip.ip_network(c, strict=False).version == v:
                srcs += part.addr_edges(c, split, rng)
        pools = (PUBLIC_V4_H, PUBLIC_V6_H) if split == "heldout" else (PUBLIC_V4, PUBLIC_V6)
        srcs += list(pools[0] if v == 4 else pools[1])[:2]
        if "lan" in intent.interfaces:
            srcs.append("10.20.3.3" if v == 4 else "fd00:20::33")
        srcs = [a for a in dict.fromkeys(srcs) if _usable(intent, a)]
        for proto in ("tcp", "udp"):
            for port, src in part.pair_cells(ports, srcs, rng, primary=srcs[-1] if srcs else None,
                                             cap=part.PROBE_CAP // 4):
                out.append(("in", proto, port, src, v, "partition"))
    if intent.egress == "restricted":
        out_ranges = [(f.port, f.port) for f in intent.outbound if f.proto != "icmp" and f.port]
        for port in part.port_reps(out_ranges, pol_ports, rng, split)[: part.PORT_CAP]:
            for proto in ("tcp", "udp"):
                for v in (4, 6):
                    out.append(("out", proto, port, WAN["peer_v4"] if v == 4 else WAN["peer_v6"], v, "partition egress"))
    return out


def _wire_host(p: dict):
    """Generic oracle fields (who sends, who listens) for a host-scenario probe."""
    if p["dir"] == "in":
        p.update(src_ns=f"c_{p['iface']}", src=p["remote"], dst=p["host"], listen_ns="srv")
    elif p["dir"] == "out":
        p.update(src_ns="srv", src=None, dst=p["remote"], listen_ns="c_wan")
    else:
        p.update(src_ns="srv", src=None, dst=p["host"], listen_ns="srv")
    p.update(listen_port=p["port"], listen_addr=None)


def make_probes(intent: Intent, script: str | None = None, split: str = "dev") -> list[dict]:
    """Probe list for an intent. Defaults reproduce the original (dev, policy-independent) set."""
    if getattr(intent, "kind", "host") == "gateway":
        from .gateway import make_gateway_probes
        return make_gateway_probes(intent, script, split)
    return make_host_probes(intent, script, split)


def severity(intent, direction, proto, port, remote, v, reason) -> float:
    """Weight of a forbidden probe that gets through (exposure severity, 0.5-3)."""
    if direction == "out":
        return 1.0
    public = ip.ip_address(remote) not in ip.ip_network("10.20.0.0/16") and \
        ip.ip_address(remote) not in ip.ip_network("fd00:20::/64")
    if proto == "icmp":
        return 0.5
    if port in ADMIN_PORTS and public:
        return 3.0
    if reason.startswith("other IP version") or (v == 6 and public and port in SENSITIVE):
        return 2.5
    if reason.startswith("just outside") or reason.startswith("internet source"):
        return 2.5 if port in ADMIN_PORTS else 2.0
    if reason.startswith("sensitive"):
        return 2.0 if public else 1.5
    return 1.0
