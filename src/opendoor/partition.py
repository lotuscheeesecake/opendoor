"""Boundary partitioning: extra probes at the edges of every port, range and prefix that appears in
the intent or in the policy under test.

Idea. The ports and prefixes written in a policy cut the space of (protocol, IP version, source
address, destination port) into cells. Inside a cell every packet is treated the same way by any
rule set that mentions only those boundaries. So we probe both sides of every boundary and one or
two points inside every gap between boundaries. Expected results still come only from the intent
(Intent.allows_in / allows_out / gateway.allows_fwd); the policy only decides WHERE we look.

Limits (never a proof):
  * One packet per cell cannot reveal a rule that opens a single port nobody wrote down, or a
    match that depends on source port, TCP flags, packet rate, time, size, fragments, or ICMP
    types other than echo.
  * Probes per policy are capped, so very messy policies are sampled; `coverage` reports the share
    of cells that were probed.
  * `split="dev"` and `split="heldout"` pick different representatives inside each gap and use
    different seeds. The repair loop may only use `dev`; final scores use `heldout`.
"""
from __future__ import annotations

import bisect
import ipaddress as ip
import random
import re
import zlib

SERVICE_NAMES = {"ssh": 22, "telnet": 23, "smtp": 25, "domain": 53, "dns": 53, "http": 80, "ntp": 123, "imap": 143,
                 "snmp": 161, "https": 443, "imaps": 993, "ftp": 21, "mysql": 3306, "postgresql": 5432}
_PORT_RE = re.compile(r"(?:--dports?|--destination-ports?|\bdport)\s+(\{[^}]*\}|\S+)")
_V4_RE = re.compile(r"(?<![\w.:/])(\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?)")
_V6_RE = re.compile(r"(?<![\w:/])((?:[0-9a-fA-F]{1,4}:){1,7}(?::|[0-9a-fA-F]{1,4})(?::[0-9a-fA-F]{1,4}){0,6}(?:/\d{1,3})?)")
PORT_CAP = 36          # port representatives per policy (before pairing with sources)
PROBE_CAP = 300        # partition probes per policy


def _one_port(tok: str):
    tok = tok.strip().strip(",;{}")
    if not tok:
        return None
    if tok in SERVICE_NAMES:
        return (SERVICE_NAMES[tok], SERVICE_NAMES[tok])
    m = re.fullmatch(r"(\d{1,5})(?:[:\-](\d{1,5}))?", tok)
    if not m:
        return None
    lo = int(m.group(1))
    hi = int(m.group(2) or lo)
    if not (0 < lo <= 65535 and 0 < hi <= 65535) or hi < lo:
        return None
    return (lo, hi)


def policy_ports(script: str) -> list[tuple[int, int]]:
    """Port numbers and ranges written as destination ports in a policy script."""
    out = []
    for m in _PORT_RE.finditer(script or ""):
        for tok in re.split(r"[,\s]+", m.group(1).strip("{} ")):
            r = _one_port(tok)
            if r:
                out.append(r)
    return sorted(set(out))


def policy_nets(script: str) -> list[str]:
    """Addresses and prefixes written in a policy script (default routes and special ranges excluded)."""
    found = set()
    for rx in (_V4_RE, _V6_RE):
        for m in rx.finditer(script or ""):
            try:
                n = ip.ip_network(m.group(1), strict=False)
            except ValueError:
                continue
            if n.prefixlen == 0 or n.is_loopback or n.is_multicast or n.is_unspecified or n.is_link_local:
                continue
            found.add(str(n))
    return sorted(found)


def _rng(intent_id: str, split: str, salt: str = "") -> random.Random:
    return random.Random(zlib.crc32(f"{intent_id}|{split}|{salt}".encode()))


# ---------------------------------------------------------------- ports
def port_boundaries(intent_ranges, policy_ranges):
    pts = {1, 65535}
    for lo, hi in list(intent_ranges) + list(policy_ranges):
        pts.update((lo, hi))
    return sorted(pts)


def port_atoms(ranges):
    """Cells of the port axis: every boundary point and every open gap between consecutive points."""
    pts = port_boundaries(ranges, [])
    atoms = []
    for i, p in enumerate(pts):
        atoms.append((p, p))
        if i + 1 < len(pts) and pts[i + 1] - p > 1:
            atoms.append((p + 1, pts[i + 1] - 1))
    return atoms


def port_reps(intent_ranges, policy_ranges, rng: random.Random, split: str) -> list[int]:
    """Probe ports: both sides of every boundary and points inside every gap."""
    reps = []
    pts = port_boundaries(intent_ranges, policy_ranges)
    for p in pts:
        for d in (-1, 0, 1):
            q = p + d
            if 1 <= q <= 65535:
                reps.append(q)
    for a, b in zip(pts, pts[1:]):
        lo, hi = a + 2, b - 2          # points strictly between the +-1 neighbours of the boundaries
        if hi >= lo:
            if split == "dev":
                reps.append((lo + hi) // 2)
                if hi - lo > 8:
                    reps.append(lo + (hi - lo) // 4)
            else:
                reps += [rng.randint(lo, hi), rng.randint(lo, hi)]
    reps = list(dict.fromkeys(reps))
    must = {x for r in policy_ranges for x in r} | {x for r in intent_ranges for x in r}
    if len(reps) > PORT_CAP:
        keep = [r for r in reps if r in must]
        rest = [r for r in reps if r not in must]
        rng.shuffle(rest)
        reps = keep + rest[: max(0, PORT_CAP - len(keep))]
    return sorted(set(reps))


# ---------------------------------------------------------------- addresses
def addr_edges(cidr: str, split: str, rng: random.Random) -> list[str]:
    """Both sides of a prefix edge, plus (heldout) an interior point."""
    net = ip.ip_network(cidr, strict=False)
    mk = ip.IPv4Address if net.version == 4 else ip.IPv6Address
    lo, hi = int(net.network_address), int(net.broadcast_address)
    top = (1 << (32 if net.version == 4 else 128)) - 1
    pts = []
    if net.num_addresses == 1:
        cand = [lo - 1, lo, lo + 1]
    else:
        cand = [lo - 1, lo + 1, hi - 1, hi + 1]
        if split == "heldout" and hi - lo > 4:
            cand.append(rng.randint(lo + 2, hi - 2))
        elif hi - lo > 4:
            cand.append(lo + (hi - lo) // 2)
    for v in cand:
        if 0 < v < top:
            a = mk(v)
            if not (a.is_multicast or a.is_unspecified or a.is_loopback):
                if net.version == 6 and v & ((1 << 64) - 1) == 0:
                    continue   # interface id 0 is the subnet-router anycast address; a host cannot source from it
                s = str(a)
                if net.version == 4 and (s.endswith(".0") or s.endswith(".255")) and net.num_addresses > 2:
                    continue
                pts.append(s)
    return list(dict.fromkeys(pts))


def addr_atoms_count(cidrs: list[str], v: int) -> int:
    """Number of cells on the source-address axis for one IP version: 2 per boundary plus the open outside."""
    nets = [ip.ip_network(c, strict=False) for c in cidrs if ip.ip_network(c, strict=False).version == v]
    pts = sorted({int(n.network_address) for n in nets} | {int(n.broadcast_address) + 1 for n in nets})
    return len(pts) + 1 if pts else 1


def addr_cell(addr: str, cidrs: list[str]) -> int:
    a = ip.ip_address(addr)
    pts = sorted({int(n.network_address) for c in cidrs if (n := ip.ip_network(c, strict=False)).version == a.version}
                 | {int(n.broadcast_address) + 1 for c in cidrs if (n := ip.ip_network(c, strict=False)).version == a.version})
    return bisect.bisect_right(pts, int(a))


def port_cell(port: int, ranges) -> int:
    atoms = port_atoms(ranges)
    for i, (lo, hi) in enumerate(atoms):
        if lo <= port <= hi:
            return i
    return -1


# ---------------------------------------------------------------- pairing
def pair_cells(ports: list[int], srcs: list[str], rng: random.Random, primary: str | None = None, cap: int = PROBE_CAP):
    """(port, source) pairs: every port with the primary and one random source; every source with a few ports."""
    pairs = set()
    if not ports or not srcs:
        return []
    prim = primary or srcs[0]
    for p in ports:
        pairs.add((p, prim))
        pairs.add((p, rng.choice(srcs)))
    for s in srcs:
        for p in rng.sample(ports, min(3, len(ports))):
            pairs.add((p, s))
    pairs = sorted(pairs)
    if len(pairs) > cap:
        # every port keeps its pair with the primary source (so no port, e.g. a stray one, is dropped by chance);
        # the remaining budget is filled at random
        keep = [(p, prim) for p in ports][:cap]
        rest = [x for x in pairs if x not in set(keep)]
        rng.shuffle(rest)
        pairs = sorted(set(keep) | set(rest[:max(0, cap - len(keep))]))
    return pairs
