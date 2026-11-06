"""Intent specification v1 (host scenarios).

An intent is the ground truth for one task: the scenario the policy runs on, and exactly which
traffic must be allowed. Everything not listed must be denied, except implicit traffic that any
working host needs (loopback, return traffic of allowed connections, IPv6 neighbour discovery).

Address plan (documentation and private ranges only, never real networks):

  wan  eth0  host 198.51.100.10/24   2001:db8:a::10/64   upstream router .1 / ::1 (default route)
  lan  eth1  host 10.20.0.10/16      fd00:20::10/64      (only in two-interface scenarios)

Internet sources come from 198.18.0.0/15, 203.0.113.0/24, 192.0.2.0/24 and 2001:db8:f000::/36.
"""
from __future__ import annotations

import ipaddress as ip
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

WAN = {"name": "eth0", "v4": "198.51.100.10/24", "v6": "2001:db8:a::10/64",
       "peer_v4": "198.51.100.1", "peer_v6": "2001:db8:a::1"}
LAN = {"name": "eth1", "v4": "10.20.0.10/16", "v6": "fd00:20::10/64",
       "peer_v4": "10.20.0.1", "peer_v6": "fd00:20::1"}

PROTOS = ("tcp", "udp", "icmp")
ANY = "any"


@dataclass(frozen=True)
class Flow:
    """Inbound (to the host) or outbound (from the host) traffic that must be allowed.

    src/dst is 'any' or a CIDR; for inbound flows it constrains the remote source, for outbound
    flows the remote destination. ipv lists the IP versions the flow applies to.
    """
    proto: str
    port: int | None = None          # None for icmp (echo request)
    remote: str = ANY
    ipv: tuple[int, ...] = (4, 6)
    service: str = ""                # human label, e.g. "SSH"

    def __post_init__(self):
        assert self.proto in PROTOS, self.proto
        assert (self.port is None) == (self.proto == "icmp"), "icmp flows have no port"
        if self.remote != ANY:
            net = ip.ip_network(self.remote, strict=False)
            object.__setattr__(self, "ipv", (net.version,))
            object.__setattr__(self, "remote", str(net))

    def matches(self, proto: str, port: int | None, remote_addr: str, ipv: int) -> bool:
        if proto != self.proto or ipv not in self.ipv:
            return False
        if self.proto != "icmp" and port != self.port:
            return False
        if self.remote == ANY:
            return True
        return ip.ip_address(remote_addr) in ip.ip_network(self.remote)


@dataclass(frozen=True)
class FFlow:
    """Forwarded traffic through a gateway that must be allowed.

    src/dst: a zone ("internet", "lan", "dmz") or a CIDR (a /32 or /128 for one host).
    proto "any" matches every protocol; port None matches every port.
    """
    src: str
    dst: str
    proto: str = "any"
    port: int | None = None
    ipv: tuple[int, ...] = (4, 6)
    service: str = ""


@dataclass
class Intent:
    id: str
    tier: str                         # T1..T5
    interfaces: list[str]             # host: ["wan"] or ["wan", "lan"]; gateway: ["wan", "lan", "dmz"]
    inbound: list[Flow]               # traffic to the host (gateway: to the firewall itself)
    egress: str = "open"              # "open": all outbound allowed; "restricted": only `outbound`
    outbound: list[Flow] = field(default_factory=list)
    request: str = ""                 # English request rendered from the intent
    notes: str = ""
    kind: str = "host"                # "host" | "gateway"
    forward: list[FFlow] = field(default_factory=list)       # gateway: forwarded traffic allowed
    dnat: list[dict] = field(default_factory=list)           # gateway: {proto, port, to, to_port, remote}
    masquerade: list[str] = field(default_factory=list)      # gateway: zones NATed to the WAN address (IPv4)

    # --- semantics -------------------------------------------------------
    def allows_in(self, proto, port, src, ipv) -> bool:
        return any(f.matches(proto, port, src, ipv) for f in self.inbound)

    def allows_out(self, proto, port, dst, ipv) -> bool:
        if self.egress == "open":
            return True
        return any(f.matches(proto, port, dst, ipv) for f in self.outbound)

    def iface(self, name: str) -> dict:
        return {"wan": WAN, "lan": LAN}[name]

    def host_addr(self, ipv: int, iface: str = "wan") -> str:
        return str(ip.ip_interface(self.iface(iface)[f"v{ipv}"]).ip)

    def iface_for(self, addr: str) -> str:
        """Interface a remote address is reached through (connected LAN, else default via WAN)."""
        a = ip.ip_address(addr)
        if "lan" in self.interfaces and a in ip.ip_interface(LAN[f"v{a.version}"]).network:
            return "lan"
        return "wan"

    # --- io ----------------------------------------------------------------
    def to_dict(self) -> dict:
        d = asdict(self)
        for key in ("inbound", "outbound", "forward"):
            d[key] = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in f.items()} for f in d[key]]
        if self.kind == "host":   # keep host intents free of gateway-only keys
            for key in ("kind", "forward", "dnat", "masquerade"):
                d.pop(key)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Intent":
        d = dict(d)
        for key in ("inbound", "outbound"):
            d[key] = [Flow(**{**f, "ipv": tuple(f.get("ipv", (4, 6)))}) for f in d.get(key, [])]
        d["forward"] = [FFlow(**{**f, "ipv": tuple(f.get("ipv", (4, 6)))}) for f in d.get("forward", [])]
        return cls(**d)

    def save(self, path: str | Path):
        Path(path).write_text(yaml.safe_dump(self.to_dict(), sort_keys=False, width=100))

    @classmethod
    def load(cls, path: str | Path) -> "Intent":
        return cls.from_dict(yaml.safe_load(Path(path).read_text()))


def load_intents(directory: str | Path) -> list[Intent]:
    return [Intent.load(p) for p in sorted(Path(directory).glob("*.yaml"))]
