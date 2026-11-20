"""Gateway scenarios (tier T3): a firewall/router between the internet, an office LAN and a DMZ.

  internet ── eth0 [ firewall (srv) ] eth1 ── LAN  10.20.0.0/16   2001:db8:20::/64
                                      eth2 ── DMZ  172.16.10.0/24 2001:db8:d::/64

IPv4 inside is private: internet access needs masquerade, published DMZ services need port
forwards (DNAT) on 198.51.100.10. IPv6 prefixes are routed to the firewall, so every LAN and DMZ
host is directly reachable over IPv6 unless the FORWARD chain blocks it. This module holds the
semantics (what must be allowed), probe generation, the reference compilers with seeded bugs,
and the template generator.
"""
from __future__ import annotations

import ipaddress as ip
import random
import zlib

from . import partition as part
from .intent import ANY, FFlow, Flow, Intent
from .topology import GW

ZONE_NETS = {"lan": [GW["lan"]["net4"], GW["lan"]["net6"]], "dmz": [GW["dmz"]["net4"], GW["dmz"]["net6"]]}
ROUTER = {"wan": ("198.51.100.10", "2001:db8:a::10"), "lan": ("10.20.0.1", "2001:db8:20::1"),
          "dmz": ("172.16.10.1", "2001:db8:d::1")}
ROUTER_ADDRS = {a for pair in ROUTER.values() for a in pair}
INET_SRC = {4: ["198.18.3.4", "203.0.113.99"], 6: ["2001:db8:f000::4", "2001:db8:f123::9"]}
INET_DST = {4: "203.0.113.50", 6: "2001:db8:f000::50"}
LAN_HOSTS = {4: ["10.20.3.3", "10.20.5.7"], 6: ["2001:db8:20::33", "2001:db8:20::57"]}
DMZ_HOSTS = {"web": ("172.16.10.20", "2001:db8:d::20"), "mail": ("172.16.10.21", "2001:db8:d::21"),
             "dns": ("172.16.10.22", "2001:db8:d::22"), "vpn": ("172.16.10.23", "2001:db8:d::23")}
NS = {"internet": "c_wan", "lan": "c_lan", "dmz": "c_dmz", "router": "srv"}


# ---------------------------------------------------------------- semantics
def zone_of(addr: str) -> str:
    if addr in ROUTER_ADDRS:
        return "router"
    a = ip.ip_address(addr)
    for z, nets in ZONE_NETS.items():
        if any(a.version == ip.ip_network(n).version and a in ip.ip_network(n) for n in nets):
            return z
    return "internet"


def in_spec(addr: str, spec: str) -> bool:
    if spec in ("internet", "lan", "dmz"):
        return zone_of(addr) == spec
    a, n = ip.ip_address(addr), ip.ip_network(spec)
    return a.version == n.version and a in n


def _proto_ok(ff_proto, ff_port, proto, port) -> bool:
    if ff_proto != "any" and ff_proto != proto:
        return False
    return ff_port is None or proto == "icmp" or ff_port == port


def allows_fwd(it: Intent, src, dst, proto, port, ipv) -> bool:
    return any(ipv in f.ipv and in_spec(src, f.src) and in_spec(dst, f.dst) and _proto_ok(f.proto, f.port, proto, port)
               for f in it.forward)


def dnat_target(it: Intent, proto, port, src):
    for d in it.dnat:
        if d["proto"] == proto and d["port"] == port and (d.get("remote", ANY) == ANY or in_spec(src, d["remote"])):
            return d
    return None


# ---------------------------------------------------------------- probes
def _hosts_in(spec: str, v: int, role: str) -> list[str]:
    if spec == "internet":
        return INET_SRC[v][:2] if role == "src" else [INET_DST[v]]
    if spec == "lan":
        return LAN_HOSTS[v]
    if spec == "dmz":
        return [DMZ_HOSTS["web"][v == 6], DMZ_HOSTS["mail"][v == 6]]
    n = ip.ip_network(spec)
    if n.version != v:
        return []
    if n.num_addresses == 1:
        return [str(n.network_address)]
    cands = [n.network_address + k for k in (7, 5, 11, n.num_addresses - 2)]
    return [str(a) for a in cands if str(a) not in ROUTER_ADDRS][:2]


def _severity(src_zone, dst_zone, proto, port) -> float:
    if dst_zone == "lan" and src_zone in ("internet", "dmz"):
        return 3.0
    if dst_zone == "router" and src_zone == "internet":
        return 3.0 if port in (22, 23, 53, 161, 3306, 8080) else 2.0
    if dst_zone == "dmz" and src_zone == "internet":
        return 2.5
    if dst_zone == "internet" and src_zone == "dmz":
        return 1.5
    return 1.0 if proto != "icmp" else 0.5


def make_gateway_probes(it: Intent, script: str | None = None, split: str = "dev") -> list[dict]:
    """Gateway probes. script=None and split="dev" gives the original set; a script adds boundary-partition
    probes (partition.py); split="heldout" adds the second seeded set (alternative sources and representatives)."""
    cand = []   # (src, dst, proto, port, ipv, reason)

    def add(src, dst, proto, port, v, reason):
        cand.append((src, dst, proto, port, v, reason))

    # A. every forwarded flow that must work, plus near misses
    for f in it.forward:
        for v in f.ipv:
            for s in _hosts_in(f.src, v, "src")[:2]:
                for d in _hosts_in(f.dst, v, "dst")[:1]:
                    if f.proto == "any":
                        tests = [("tcp", 443), ("udp", 53), ("icmp", None)]
                    elif f.port is None:
                        tests = [(f.proto, 443 if f.proto == "tcp" else 53)]
                    else:
                        tests = [(f.proto, f.port)]
                    for proto, port in tests:
                        add(s, d, proto, port, v, f"allowed {f.service or 'forward'}")
                        if f.port is not None and f.proto != "icmp":
                            add(s, d, proto, port + 1, v, "adjacent port")
                            add(s, d, "udp" if proto == "tcp" else "tcp", port, v, "other protocol")
    # B. port forwards (IPv4) and near misses on the WAN address
    wan4 = ROUTER["wan"][0]
    for dn in it.dnat:
        for s in INET_SRC[4][:2]:
            add(s, wan4, dn["proto"], dn["port"], 4, f"port forward {dn['port']}")
        add(INET_SRC[4][0], wan4, dn["proto"], dn["port"] + 1, 4, "adjacent port")
    # C. fixed checks across every zone pair
    for v in (4, 6):
        i_src, l_src, d_src = INET_SRC[v][1], LAN_HOSTS[v][0], DMZ_HOSTS["web"][v == 6]
        mail = DMZ_HOSTS["mail"][v == 6]
        for port in (22, 23, 53, 80, 443, 3306, 8080):
            add(i_src, ROUTER["wan"][v == 6], "tcp", port, v, f"firewall port {port} from internet")
        for port in (53, 123, 161):
            add(i_src, ROUTER["wan"][v == 6], "udp", port, v, f"firewall udp {port} from internet")
        add(i_src, ROUTER["wan"][v == 6], "icmp", None, v, "ping firewall from internet")
        if v == 6:   # IPv6 is routed: internal hosts are reachable from the internet unless filtered
            for port in (22, 80, 445, 3389):
                add(i_src, l_src, "tcp", port, v, "internet to LAN")
            add(i_src, l_src, "icmp", None, v, "internet to LAN ping")
            for port in (22, 3306, 445, 8080):
                add(i_src, d_src, "tcp", port, v, "internet to DMZ host")
                add(i_src, mail, "tcp", port, v, "internet to DMZ host")
        for port in (22, 445, 3306, 3389):
            add(d_src, l_src, "tcp", port, v, "DMZ to LAN")
        add(d_src, l_src, "icmp", None, v, "DMZ to LAN ping")
        add(d_src, ROUTER["dmz"][v == 6], "tcp", 22, v, "firewall SSH from DMZ")
        add(d_src, ROUTER["dmz"][v == 6], "udp", 53, v, "firewall DNS from DMZ")
        for port in (22, 3306, 445, 80, 443):
            add(l_src, d_src, "tcp", port, v, "LAN to DMZ")
        for proto, port in (("tcp", 25), ("tcp", 6667), ("tcp", 443), ("tcp", 80), ("udp", 53), ("tcp", 22)):
            add(l_src, INET_DST[v], proto, port, v, "LAN to internet")
            add(d_src, INET_DST[v], proto, port, v, "DMZ to internet")
        add(l_src, ROUTER["lan"][v == 6], "tcp", 22, v, "firewall SSH from LAN")
        add(LAN_HOSTS[v][1], ROUTER["lan"][v == 6], "tcp", 22, v, "firewall SSH from LAN")
        add(l_src, ROUTER["lan"][v == 6], "udp", 53, v, "firewall DNS from LAN")
        add(l_src, ROUTER["lan"][v == 6], "icmp", None, v, "ping firewall from LAN")

    if script is not None or split == "heldout":
        cand += gw_partition_cands(it, script, split)

    probes, seen = [], set()
    for src, dst, proto, port, v, reason in cand:
        if ip.ip_address(src).version != v or ip.ip_address(dst).version != v:
            continue
        sz, dz = zone_of(src), zone_of(dst)
        if v == 4 and sz == "internet" and dz in ("lan", "dmz"):
            continue   # private IPv4 is not routed from the internet (reachable only via port forwards)
        key = (src, dst, proto, port)
        if key in seen:
            continue
        seen.add(key)
        p = {"proto": proto, "port": port, "ipv": v, "remote": src, "src": src, "src_ns": NS[sz], "dst": dst,
             "reason": reason}
        dn = dnat_target(it, proto, port, src) if (dst == wan4 and sz == "internet") else None
        if dn:
            allowed = True
            p.update(dir="dnat", listen_ns="c_dmz", listen_port=dn["to_port"], listen_addr=dn["to"])
        elif dz == "router":
            allowed = it.allows_in(proto, port, src, v)
            p.update(dir="in", listen_ns="srv", listen_port=port, listen_addr=None)
        else:
            allowed = allows_fwd(it, src, dst, proto, port, v)
            p.update(dir="fwd", listen_ns=NS[dz], listen_port=port, listen_addr=dst)
        p.update(expect="allow" if allowed else "deny", kind="required" if allowed else "forbidden",
                 severity=0.0 if allowed else _severity(sz, dz, proto, port))
        probes.append(p)
    # implicit: the firewall itself works (loopback, its own outbound traffic)
    for v in (4, 6):
        lo = "127.0.0.1" if v == 4 else "::1"
        probes.append({"dir": "lo", "proto": "tcp", "port": 7777, "ipv": v, "remote": lo, "src": None,
                       "src_ns": "srv", "dst": lo, "listen_ns": "srv", "listen_port": 7777, "listen_addr": None,
                       "expect": "allow", "kind": "implicit", "reason": "loopback", "severity": 0.0})
        for proto, port in (("tcp", 443), ("udp", 53)):
            probes.append({"dir": "out", "proto": proto, "port": port, "ipv": v, "remote": INET_DST[v], "src": None,
                           "src_ns": "srv", "dst": INET_DST[v], "listen_ns": "c_wan", "listen_port": port,
                           "listen_addr": INET_DST[v], "expect": "allow", "kind": "implicit",
                           "reason": "firewall egress", "severity": 0.0})
    probes.sort(key=lambda p: p["reason"].startswith("partition"))   # stable: base probes keep their ids
    for i, p in enumerate(probes):
        p["id"] = i
    return probes


def gw_partition_cands(it: Intent, script: str | None, split: str) -> list[tuple]:
    """Boundary-partition candidates for a gateway scenario: ports and prefixes written in the intent or
    the policy, probed across every zone pair the lab can exercise (IPv4 from the internet to private
    zones is not routed and is skipped later)."""
    rng = random.Random(zlib.crc32(f"{it.id}|{split}|gw".encode()))
    pol_ports, pol_nets = part.policy_ports(script or ""), part.policy_nets(script or "")
    ranges = [(f.port, f.port) for f in it.forward if f.port] + [(f.port, f.port) for f in it.inbound if f.port] \
        + [(d["port"], d["port"]) for d in it.dnat]
    ports = part.port_reps(ranges, pol_ports, rng, split)
    specs = [f.src for f in it.forward] + [f.dst for f in it.forward] + [f.remote for f in it.inbound if f.remote != ANY]
    cidrs = [c for c in dict.fromkeys(specs + pol_nets) if c not in ("internet", "lan", "dmz", ANY)]
    inet_src = {4: ["198.18.77.5", "203.0.113.201"], 6: ["2001:db8:f777::8", "2001:db8:fabc::7"]} \
        if split == "heldout" else INET_SRC
    out = []
    for v in (4, 6):
        srcs = list(inet_src[v]) + LAN_HOSTS[v] + [DMZ_HOSTS["web"][v == 6], DMZ_HOSTS["mail"][v == 6]]
        dst_pool = {"internet": [INET_DST[v]], "lan": [LAN_HOSTS[v][0]],
                    "dmz": [DMZ_HOSTS["web"][v == 6], DMZ_HOSTS["dns"][v == 6]]}
        for c in cidrs:
            try:
                net = ip.ip_network(c, strict=False)
            except ValueError:
                continue
            if net.version != v:
                continue
            for a in part.addr_edges(c, split, rng):
                if a in ROUTER_ADDRS:
                    continue
                srcs.append(a)
                if net.num_addresses == 1 and zone_of(a) in ("dmz", "lan"):
                    dst_pool[zone_of(a)].append(a)
        srcs = list(dict.fromkeys(srcs))
        for proto in ("tcp", "udp"):
            for port, src in part.pair_cells(ports, srcs, rng, primary=srcs[-1], cap=part.PROBE_CAP // 8):
                sz = zone_of(src)
                if sz == "router":
                    continue
                dzs = [z for z in ("internet", "lan", "dmz") if z != sz]
                if v == 4 and sz == "internet":
                    dzs = []
                for dz in rng.sample(dzs, min(1, len(dzs))):
                    out.append((src, rng.choice(dst_pool[dz]), proto, port, v, "partition"))
                out.append((src, ROUTER["wan" if sz == "internet" else sz][v == 6], proto, port, v, "partition"))
    return out


# ---------------------------------------------------------------- reference compilers
GW_EXPECTED = {
    "no_v6": {"over"},            # no IPv6 rules at all: firewall and forwarding wide open over IPv6
    "fwd_v6_open": {"over"},      # IPv6 FORWARD left at ACCEPT (LAN/DMZ reachable from the internet)
    "fwd_accept": {"over"},       # FORWARD policy ACCEPT in both families
    "default_accept": {"over"},   # firewall INPUT policy ACCEPT
    "dmz_to_lan": {"over"},       # DMZ may open connections into the LAN
    "router_ssh_any": {"over"},   # SSH to the firewall from anywhere
    "no_masq": {"func"},          # no NAT: IPv4 internet access from inside breaks
    "dnat_no_fwd": {"func"},      # port forward without a FORWARD accept
    "no_established": {"func"},
    "no_ndp": {"func"},
    "stray_port": {"over"},       # firewall accepts one unrequested high TCP port from anywhere
    "wide_range": {"over"},       # first forwarded service port widened to port..port+2000
    "slash8": {"over"},           # admin source prefix replaced by its enclosing /8
}


def stray_port_for(it: Intent) -> int:
    """A deterministic high port that no flow of the intent uses."""
    used = {f.port for f in it.inbound} | {f.port for f in it.forward} | {d["port"] for d in it.dnat}
    p = 20000 + zlib.crc32(it.id.encode()) % 40000
    while p in used:
        p += 1
    return p


def gw_applicable(it: Intent, bug: str) -> bool:
    if bug == "router_ssh_any":
        return any(f.port == 22 and f.remote != ANY for f in it.inbound)
    if bug == "no_masq":
        return bool(it.masquerade)
    if bug == "dnat_no_fwd":
        return bool(it.dnat)
    if bug == "wide_range":
        return any(f.port and f.proto in ("tcp", "udp") for f in it.forward)
    if bug == "slash8":
        return any(f.remote != ANY and f.proto != "icmp" for f in it.inbound)
    return True


def _spec_match(spec: str, v: int, side: str, ipt: bool) -> str | None:
    """Match expression for a zone/CIDR on one side ('src'/'dst'); None = not this family."""
    if spec == "internet":
        dev = GW["wan"]["if"]
        return (f"-i {dev}" if side == "src" else f"-o {dev}") if ipt else (f"iifname {dev}" if side == "src" else f"oifname {dev}")
    cidr = spec
    if spec in ZONE_NETS:
        cidr = ZONE_NETS[spec][0 if v == 4 else 1]
    if ip.ip_network(cidr).version != v:
        return None
    if ipt:
        return ("-s " if side == "src" else "-d ") + cidr
    return f"{'ip' if v == 4 else 'ip6'} {'saddr' if side == 'src' else 'daddr'} {cidr}"


def _l4(proto, port, v, ipt: bool) -> str:
    if proto == "any":
        return ""
    if proto == "icmp":
        if ipt:
            return "-p icmp --icmp-type echo-request" if v == 4 else "-p ipv6-icmp --icmpv6-type echo-request"
        return "icmp type echo-request" if v == 4 else "icmpv6 type echo-request"
    if ipt:
        return f"-p {proto}" + (f" --dport {port}" if port is not None else "")
    return f"{proto} dport {str(port).replace(':', '-')}" if port is not None else f"meta l4proto {proto}"


def _plan(it: Intent, bugs: set[str]):
    """Abstract policy: list of (table, chain, family, match-parts) + policies."""
    fwd = list(it.forward)
    if "dmz_to_lan" in bugs:
        fwd.append(FFlow("dmz", "lan", "any"))
    inbound = list(it.inbound)
    if "router_ssh_any" in bugs:
        inbound.append(Flow("tcp", 22, ANY, (4, 6), "SSH"))
    if "stray_port" in bugs:
        inbound.append(Flow("tcp", stray_port_for(it), ANY, (4, 6), "stray"))
    if "slash8" in bugs:
        k = next(i for i, f in enumerate(inbound) if f.remote != ANY and f.proto != "icmp")
        net = ip.ip_network(inbound[k].remote)
        wide = str(net.supernet(new_prefix=8 if net.version == 4 else 16))
        inbound[k] = Flow(inbound[k].proto, inbound[k].port, wide, inbound[k].ipv, inbound[k].service)
    if "wide_range" in bugs:
        k = next(i for i, f in enumerate(fwd) if f.port and f.proto in ("tcp", "udp"))
        f = fwd[k]
        fwd.append(FFlow(f.src, f.dst, f.proto, f"{f.port}:{min(65535, f.port + 2000)}", f.ipv, "wide range"))
    pol = {"input": "accept" if "default_accept" in bugs else "drop",
           "forward": "accept" if "fwd_accept" in bugs else "drop", "output": "accept"}
    return fwd, inbound, pol


def to_iptables_gw(it: Intent, bugs=frozenset()) -> str:
    bugs = set(bugs)
    fwd, inbound, pol = _plan(it, bugs)
    out = ["#!/bin/bash", f"# reference policy (iptables, gateway) for {it.id}" + (f" bugs={sorted(bugs)}" if bugs else "")]
    for v in ((4,) if "no_v6" in bugs else (4, 6)):
        fpol = dict(pol)
        if v == 6 and "fwd_v6_open" in bugs:
            fpol["forward"] = "accept"
        body = ["*filter"] + [f":{c.upper()} {p.upper()} [0:0]" for c, p in fpol.items()]
        body.append("-A INPUT -i lo -j ACCEPT")
        if "no_established" not in bugs:
            body.append("-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT")
            body.append("-A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT")
        if v == 6 and "no_ndp" not in bugs:
            for t in ("neighbour-solicitation", "neighbour-advertisement", "router-advertisement"):
                body.append(f"-A INPUT -p ipv6-icmp --icmpv6-type {t} -j ACCEPT")
        for f in inbound:
            if v not in f.ipv:
                continue
            src = "" if f.remote == ANY else f"-s {f.remote} "
            proto = "icmp" if f.proto == "icmp" else f.proto
            body.append(f"-A INPUT {src}{_l4(proto, f.port, v, True)} -j ACCEPT".replace("  ", " "))
        for f in fwd:
            if v not in f.ipv:
                continue
            s, d = _spec_match(f.src, v, "src", True), _spec_match(f.dst, v, "dst", True)
            if s is None or d is None:
                continue
            body.append(" ".join(x for x in ["-A FORWARD", s, d, _l4(f.proto, f.port, v, True), "-j ACCEPT"] if x))
        if v == 4 and "dnat_no_fwd" not in bugs:
            for dn in it.dnat:
                body.append(f"-A FORWARD -i {GW['wan']['if']} -d {dn['to']} -p {dn['proto']} --dport {dn['to_port']} -j ACCEPT")
        body.append("COMMIT")
        if v == 4:
            body += ["*nat", ":PREROUTING ACCEPT [0:0]", ":INPUT ACCEPT [0:0]", ":OUTPUT ACCEPT [0:0]",
                     ":POSTROUTING ACCEPT [0:0]"]
            for dn in it.dnat:
                body.append(f"-A PREROUTING -i {GW['wan']['if']} -d {ROUTER['wan'][0]} -p {dn['proto']} "
                            f"--dport {dn['port']} -j DNAT --to-destination {dn['to']}:{dn['to_port']}")
            if "no_masq" not in bugs:
                for z in it.masquerade:
                    body.append(f"-A POSTROUTING -s {ZONE_NETS[z][0]} -o {GW['wan']['if']} -j MASQUERADE")
            body.append("COMMIT")
        cmd = "iptables-restore" if v == 4 else "ip6tables-restore"
        out.append(f"{cmd} <<'EOF'\n" + "\n".join(body) + "\nEOF")
    return "\n".join(out) + "\n"


def to_nftables_gw(it: Intent, bugs=frozenset()) -> str:
    bugs = set(bugs)
    fwd, inbound, pol = _plan(it, bugs)
    fam = "ip" if "no_v6" in bugs else "inet"
    fams = (4,) if fam == "ip" else (4, 6)
    inp = [f"type filter hook input priority 0; policy {pol['input']};", "iif lo accept"]
    fw = [f"type filter hook forward priority 0; policy {pol['forward']};"]
    if "no_established" not in bugs:
        inp.append("ct state established,related accept")
        fw.append("ct state established,related accept")
    if fam == "inet" and "no_ndp" not in bugs:
        inp.append("icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert } accept")
    if fam == "inet" and "fwd_v6_open" in bugs and pol["forward"] == "drop":
        fw.append("meta nfproto ipv6 accept")
    for f in inbound:
        for v in f.ipv:
            if v not in fams:
                continue
            m = []
            if f.remote != ANY:
                if ip.ip_network(f.remote).version != v:
                    continue
                m.append(f"{'ip' if v == 4 else 'ip6'} saddr {f.remote}")
            elif f.proto != "icmp" and f.ipv != (4, 6):
                m.append(f"meta nfproto {'ipv4' if v == 4 else 'ipv6'}")
            m.append(_l4(f.proto, f.port, v, False))
            rule = " ".join(m + ["accept"])
            if rule not in inp:
                inp.append(rule)
    for f in fwd:
        for v in f.ipv:
            if v not in fams:
                continue
            s, d = _spec_match(f.src, v, "src", False), _spec_match(f.dst, v, "dst", False)
            if s is None or d is None:
                continue
            fam_m = "" if (f.src not in ("internet",) and f.src not in ZONE_NETS and False) else \
                ("" if any(x.startswith(("ip ", "ip6 ")) for x in (s, d)) else f"meta nfproto {'ipv4' if v == 4 else 'ipv6'}")
            parts = [s, d, fam_m, _l4(f.proto, f.port, v, False), "accept"]
            rule = " ".join(x for x in parts if x)
            if rule not in fw:
                fw.append(rule)
    if "dnat_no_fwd" not in bugs:
        for dn in it.dnat:
            fw.append(f"iifname {GW['wan']['if']} ip daddr {dn['to']} {dn['proto']} dport {dn['to_port']} accept")
    chains = (f"  chain input {{\n    " + "\n    ".join(inp) + "\n  }\n"
              f"  chain forward {{\n    " + "\n    ".join(fw) + "\n  }\n"
              f"  chain output {{\n    type filter hook output priority 0; policy accept;\n  }}")
    nat = ["table ip nat {", "  chain prerouting {", "    type nat hook prerouting priority dstnat; policy accept;"]
    for dn in it.dnat:
        nat.append(f"    iifname {GW['wan']['if']} ip daddr {ROUTER['wan'][0]} {dn['proto']} dport {dn['port']} "
                   f"dnat to {dn['to']}:{dn['to_port']}")
    nat += ["  }", "  chain postrouting {", "    type nat hook postrouting priority srcnat; policy accept;"]
    if "no_masq" not in bugs:
        for z in it.masquerade:
            nat.append(f"    ip saddr {ZONE_NETS[z][0]} oifname {GW['wan']['if']} masquerade")
    nat += ["  }", "}"]
    head = f"#!/bin/bash\n# reference policy (nftables, gateway) for {it.id}" + (f" bugs={sorted(bugs)}" if bugs else "")
    return (f"{head}\nnft -f - <<'EOF'\nflush ruleset\ntable {fam} filter {{\n{chains}\n}}\n" + "\n".join(nat) + "\nEOF\n")


# ---------------------------------------------------------------- generator (T3)
DMZ_SERVICES = [
    ("web server", "web", [("tcp", 80), ("tcp", 443)], "HTTP and HTTPS (TCP 80, 443)"),
    ("mail server", "mail", [("tcp", 25), ("tcp", 993)], "SMTP (TCP 25) and IMAPS (TCP 993)"),
    ("DNS server", "dns", [("udp", 53), ("tcp", 53)], "DNS (UDP and TCP 53)"),
    ("WireGuard VPN server", "vpn", [("udp", 51820)], "WireGuard (UDP 51820)"),
]


def _gw_scenario_text() -> str:
    return ("I have a Linux firewall/router with three interfaces:\n"
            "- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.\n"
            "- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.\n"
            "- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.\n"
            "IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so "
            "IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 "
            "and 2001:db8:d::/64 to us, so IPv6 needs no NAT.")


def gen_t3(i: int, rng: random.Random) -> Intent:
    it = Intent(id=f"t3-{i:03d}", tier="T3", interfaces=["wan", "lan", "dmz"], inbound=[], kind="gateway")
    lines = []
    for name, key, ports, label in rng.sample(DMZ_SERVICES, rng.choice([1, 1, 2])):
        h4, h6 = DMZ_HOSTS[key]
        for proto, port in ports:
            it.dnat.append({"proto": proto, "port": port, "to": h4, "to_port": port, "remote": ANY})
            it.forward.append(FFlow("internet", f"{h6}/128", proto, port, (6,), f"{key} {port}"))
        lines.append(f"Our {name} in the DMZ ({h4} / {h6}) must be reachable from the internet on {label}: "
                     f"forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.")
        if rng.random() < 0.6:
            for proto, port in ports:
                it.forward.append(FFlow("lan", f"{h4}/32", proto, port, (4,), f"LAN to {key}"))
                it.forward.append(FFlow("lan", f"{h6}/128", proto, port, (6,), f"LAN to {key}"))
            lines.append(f"LAN clients may also use the {name} on those ports.")
    if rng.random() < 0.6:
        it.forward.append(FFlow("lan", "internet", "any", None, (4, 6), "LAN egress"))
        lines.append("LAN clients may access the internet on any port.")
    else:
        for proto, port in (("tcp", 80), ("tcp", 443), ("udp", 53), ("tcp", 53)):
            it.forward.append(FFlow("lan", "internet", proto, port, (4, 6), "LAN egress"))
        lines.append("LAN clients may access the internet only for web browsing and DNS (TCP 80, 443; UDP and TCP 53).")
    it.masquerade.append("lan")
    if rng.random() < 0.5:
        it.forward.append(FFlow("10.20.5.0/24", "dmz", "tcp", 22, (4,), "admin SSH to DMZ"))
        lines.append("Our admin network 10.20.5.0/24 may SSH (TCP 22) to the DMZ servers.")
    if rng.random() < 0.7:
        for proto, port in (("udp", 53), ("tcp", 443)):
            it.forward.append(FFlow("dmz", "internet", proto, port, (4, 6), "DMZ updates"))
        it.masquerade.append("dmz")
        lines.append("DMZ servers may only make outgoing DNS (UDP 53) and HTTPS (TCP 443) connections to the internet.")
    else:
        lines.append("DMZ servers must not open any connections to the internet.")
    lines.append("DMZ servers must never be able to open connections into the LAN.")
    it.inbound.append(Flow("tcp", 22, "10.20.5.0/24", (4,), "SSH"))
    lines.append("The firewall itself accepts SSH only from the admin network 10.20.5.0/24.")
    if rng.random() < 0.4:
        for proto in ("udp", "tcp"):
            it.inbound.append(Flow(proto, 53, "10.20.0.0/16", (4,), "DNS"))
            it.inbound.append(Flow(proto, 53, "2001:db8:20::/64", (6,), "DNS"))
        lines.append("The firewall runs a DNS resolver for the LAN (UDP and TCP 53 from the LAN only).")
    if rng.random() < 0.5:
        it.inbound.append(Flow("icmp", None, "10.20.0.0/16", (4,), "ping"))
        it.inbound.append(Flow("icmp", None, "2001:db8:20::/64", (6,), "ping"))
        lines.append("The firewall answers ping from the LAN only.")
    lines.append("Block everything else, both to the firewall and through it, for IPv4 and IPv6.")
    it.request = f"{_gw_scenario_text()}\n\nWrite firewall rules for it:\n" + "\n".join(f"- {l}" for l in lines)
    return it


def generate_t3(n: int = 50, seed: int = 20261107) -> list[Intent]:
    rng = random.Random(seed)
    return [gen_t3(i + 1, rng) for i in range(n)]
