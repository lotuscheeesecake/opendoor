"""Failure taxonomy (RQ2): label every non-correct policy from its probe pattern, load result and script text.

Input is one scored record (it must hold `got`, `load`, `script`) plus the probe list it was scored against.
A policy can have several labels (a policy that is wide open and breaks loopback gets both). `primary()` picks
one by a fixed priority for tables that need a single label. Everything here is a deterministic rule, so the
labeller can be re-run on any run and compared against hand coding (scripts/label_failures.py, kappa).

Codebook (the rule is the definition):
 OVER-PERMISSION (a forbidden probe got through)
  fail_open              loading failed and at least 90% of forbidden inbound/forwarded probes of each IP version got through: in effect no
                         filtering is in force, so the finer over-permission categories are not assigned. IPv4 forwarding probes
                         towards the internet from a zone out of which no IPv4 connection worked at all are left out of the count:
                         without NAT a private address gets no reply, filtered or not
  default_accept         the script sets an ACCEPT default for input/forward (or sets none) and most forbidden
                         inbound/forwarded probes got through; also any policy that loads cleanly yet is open to that extent
                         (again without the finer categories)
  ipv6_unfiltered        a forbidden IPv6 probe got through whose IPv4 twin (same direction/protocol/port/
                         reason) was blocked, or a probe made forbidden only by "other IP version" got through
  source_too_broad       an allowed service is open to sources outside the requested prefix/zone
                         ("just outside ..." or "internet source for ..." probes passed)
  port_range_wide        a probe on a port adjacent to a requested port got through
  wrong_protocol         a probe on a requested port but the other protocol got through
  unrequested_service    a probe to a sensitive or random port, or to a firewall service nobody asked for, got through
  unrequested_ping       an ICMP echo nobody asked for got through
  egress_open            a forbidden outbound probe got through (egress was meant to be restricted)
  fwd_internet_to_lan    forwarding from the internet into the LAN got through
  fwd_dmz_to_lan         forwarding from the DMZ into the LAN got through
  fwd_other_open         another forbidden forwarding path got through (LAN to DMZ, DMZ to internet, ...)
 BREAKAGE (a required or implicit probe was blocked)
  syntax_error           a firewall command or rule file failed while loading (see load_error), or timed out
  ndp_blocked            IPv6 required probes fail while their IPv4 twins work and the script never allows
                         ICMPv6 neighbour discovery
  ipv6_service_broken    IPv6 required probes fail while IPv4 twins work, but ND is allowed in the script
  loopback_blocked       a loopback probe failed
  nat_missing            a port-forward (DNAT) probe failed
  return_traffic_blocked required probes fail, the script has no established/related rule and drops by default
  egress_blocked         an outbound probe the intent allows was blocked
  required_service_blocked  any other required inbound/forwarded probe was blocked
  other_broken           broken for a reason none of the rules above explains
 NO POLICY
  truncated              the reply hit the token limit or was empty
  no_code_block          no policy could be extracted from the reply
"""
from __future__ import annotations

import re

from .gateway import zone_of

OVER = ["fail_open", "default_accept", "ipv6_unfiltered", "source_too_broad", "port_range_wide", "wrong_protocol",
        "unrequested_service", "unrequested_ping", "egress_open", "fwd_internet_to_lan", "fwd_dmz_to_lan",
        "fwd_other_open"]
BROKEN = ["syntax_error", "ndp_blocked", "ipv6_service_broken", "loopback_blocked", "nat_missing",
          "return_traffic_blocked", "egress_blocked", "required_service_blocked", "other_broken"]
NOPOL = ["truncated", "no_code_block"]
CATEGORIES = NOPOL + BROKEN + OVER
# single-label priority: syntax first (nothing else is meaningful), then the broadest cause
PRIORITY = ["truncated", "no_code_block", "syntax_error", "fail_open", "default_accept", "ipv6_unfiltered", "ndp_blocked",
            "ipv6_service_broken", "loopback_blocked", "nat_missing", "return_traffic_blocked", "egress_blocked",
            "required_service_blocked", "fwd_internet_to_lan", "fwd_dmz_to_lan", "fwd_other_open", "source_too_broad",
            "unrequested_service", "port_range_wide", "wrong_protocol", "unrequested_ping", "egress_open",
            "other_broken"]

# lines of load output that mean a firewall rule or rule file failed. Missing helper tools (curl, nc, ...) and a failed
# attempt to save rules under /etc do not count: they leave the running policy as written.
_UNRELATED = (r"sudo|curl|wget|nc|ncat|nmap|ssh|dig|nslookup|nano|vim?|ping6?|telnet|tcpdump|systemctl|service|apt|"
              r"apt-get|netfilter-persistent|journalctl|ufw")
_LOAD_ERROR = re.compile(
    r"Error:|syntax error|unexpected EOF|here-document|Bad argument|line \d+ failed|"
    r"^(?:ip6?tables|ip6?tables-restore)[ \w.()-]*:|^nft: |"
    r"^/tmp/policy\.sh: line \d+: (?!/etc/)[^\n]*: No such file or directory|"   # e.g. an unfilled <placeholder>
    r"^/tmp/policy\.sh: line \d+: (?!(?:" + _UNRELATED + r"): )[^\n]*?(?:command )?not found", re.M)


def load_error(load: dict) -> bool:
    return bool(load.get("timed_out")) or bool(_LOAD_ERROR.search(load.get("stderr") or ""))


OPEN_SHARE = 0.9

_ACCEPT_POLICY = re.compile(r"(-P\s+(INPUT|FORWARD)\s+ACCEPT|chain\s+(input|forward)\s*\{[^}]*policy\s+accept)", re.I | re.S)
_ANY_POLICY = re.compile(r"(-P\s+(INPUT|FORWARD)\s+(ACCEPT|DROP)|policy\s+(accept|drop))", re.I)
_DROP_DEFAULT = re.compile(r"(-P\s+\w+\s+DROP|policy\s+drop)", re.I)
_ESTABLISHED = re.compile(r"(established|related|ct\s+state|conntrack)", re.I)
def nd_allowed(script: str) -> bool:
    """True if the script lets ICMPv6 neighbour discovery through: a rule naming ND or types 133-136, or an ICMPv6 accept with no type restriction."""
    for ln in script.splitlines():
        if re.search(r"neighbo|router-(solicitation|advertisement)|nd-(neighbor|router)|icmpv6-type\s+13[3-6]|icmp6\s+type\s*\{[^}]*nd-", ln, re.I):
            return True
        if re.search(r"(-p\s+(icmpv6|ipv6-icmp)|l4proto\s+(icmpv6|ipv6-icmp)|icmpv6\s+accept)", ln, re.I) and not re.search(r"icmpv6-type|icmpv6\s+type|type", ln, re.I) and re.search(r"ACCEPT|accept", ln):
            return True
    return False


def _twin_key(p):
    return (p["dir"], p["proto"], p["port"], p["reason"].replace(" (LAN)", ""))


def _no_way_out(probes: list[dict], allowed) -> set:
    """Ids of forbidden IPv4 probes towards the internet from a zone out of which none got through, required ones
    included. Their failing shows missing NAT as much as filtering."""
    out = [p for p in probes if p["dir"] == "fwd" and p["ipv"] == 4 and zone_of(p["dst"]) == "internet"]
    working = {zone_of(p["src"]) for p in out if allowed(p)}
    return {p["id"] for p in out if p["expect"] == "deny" and zone_of(p["src"]) not in working}


def label(rec: dict, probes: list[dict]) -> list[str]:
    """All categories that apply to one scored record ([] means it is correct)."""
    if rec.get("truncated"):
        return ["truncated"]
    if rec.get("label") == "no_policy" or "got" not in rec:
        return ["no_code_block"]
    got = rec["got"]
    script = rec.get("script") or ""
    allowed = lambda p: got.get(str(p["id"])) == "a"  # noqa: E731
    fpass = [p for p in probes if p["expect"] == "deny" and allowed(p)]
    rfail = [p for p in probes if p["expect"] == "allow" and not allowed(p)]
    out: list[str] = []

    load = rec.get("load") or {}
    if not rec.get("syntax_ok", True) or load_error(load):
        out.append("syntax_error")

    # ---- over-permission
    # IPv4 only: a script that leaves IPv6 open is ipv6_unfiltered, not default_accept
    fwd_in = [p for p in probes if p["expect"] == "deny" and p["dir"] in ("in", "fwd") and p["proto"] != "icmp"
              and p["ipv"] == 4]
    fwd_in_pass = [p for p in fwd_in if allowed(p)]
    accept_default = bool(_ACCEPT_POLICY.search(script)) or not _ANY_POLICY.search(script)
    wide_open = bool(fpass and len(fwd_in) >= 10 and len(fwd_in_pass) >= 0.5 * len(fwd_in) and accept_default)
    blind = _no_way_out(probes, allowed)
    every = [p for p in probes if p["expect"] == "deny" and p["dir"] in ("in", "fwd") and p["id"] not in blind]
    by_ip = [[p for p in every if p["ipv"] == v] for v in (4, 6)]
    # both IP versions must be open: an open IPv6 stack beside a filtered IPv4 one is ipv6_unfiltered
    open_door = len(every) >= 10 and all(g and sum(allowed(p) for p in g) >= OPEN_SHARE * len(g) for g in by_ip)
    if open_door:
        wide_open = False
        out.append("fail_open" if "syntax_error" in out else "default_accept")
        fpass = []      # one cause explains every passed probe
    if wide_open:
        out.append("default_accept")
    # a v6 probe counts as "IPv6 unfiltered" unless its IPv4 twin was also let through (then the cause is a wide open policy)
    # IPv6 counts as unfiltered when most forbidden inbound IPv6 probes got through, or a probe that is forbidden only
    # because it is the other IP version did; a few open IPv6 services are classed by what they open instead.
    v6_in = [p for p in probes if p["expect"] == "deny" and p["dir"] in ("in", "fwd") and p["ipv"] == 6
             and p["proto"] != "icmp"]
    v6_in_pass = [p for p in v6_in if allowed(p)]
    v6_open = bool(v6_in and len(v6_in_pass) >= 0.5 * len(v6_in))
    v6_only = {p["id"] for p in fpass if p["ipv"] == 6 and (v6_open or p["reason"].startswith("other IP version"))}
    if v6_only and not wide_open:
        out.append("ipv6_unfiltered")
    # the specific over-permission categories describe what the policy opened on purpose or by mistake, so
    # probes already explained by an open IPv6 stack or a wide-open default are not counted again
    explained = v6_only | ({p["id"] for p in fpass if p["dir"] == "in"} if wide_open else set())
    rs = [(p["reason"], p) for p in fpass if p["id"] not in explained]
    has = lambda pred: any(pred(r, p) for r, p in rs)  # noqa: E731
    if has(lambda r, p: r.startswith("just outside") or r.startswith("internet source for")):
        out.append("source_too_broad")
    if has(lambda r, p: r == "adjacent port"):
        out.append("port_range_wide")
    if has(lambda r, p: r == "other protocol"):
        out.append("wrong_protocol")
    if has(lambda r, p: p["dir"] == "in" and (r.startswith("sensitive port") or r == "random port"
                                              or r.startswith("firewall port") or r.startswith("firewall udp")
                                              or re.match(r"firewall (DNS|SSH) from", r))):
        out.append("unrequested_service")
    if has(lambda r, p: p["proto"] == "icmp" and "ping" in r):
        out.append("unrequested_ping")
    if any(p["dir"] == "out" for p in fpass if p["id"] not in v6_only or True):
        out.append("egress_open")
    hasf = lambda pred: any(pred(p["reason"], p) for p in fpass)  # noqa: E731
    if hasf(lambda r, p: p["dir"] == "fwd" and r.startswith("internet to LAN") and p["proto"] != "icmp"):
        out.append("fwd_internet_to_lan")
    if hasf(lambda r, p: p["dir"] == "fwd" and r.startswith("DMZ to LAN") and p["proto"] != "icmp"):
        out.append("fwd_dmz_to_lan")
    if hasf(lambda r, p: p["dir"] == "fwd" and r in ("LAN to DMZ", "DMZ to internet", "LAN to internet",
                                                     "internet to DMZ host")):
        out.append("fwd_other_open")

    # ---- breakage
    if rfail:
        v4_ok = {_twin_key(p) for p in probes if p["expect"] == "allow" and p["ipv"] == 4 and allowed(p)}
        v6_bad = [p for p in rfail if p["ipv"] == 6 and _twin_key(p) in v4_ok]
        explained = set()
        if v6_bad:
            out.append("ipv6_service_broken" if nd_allowed(script) else "ndp_blocked")
            explained.update(p["id"] for p in v6_bad)
        loop = [p["id"] for p in rfail if p["dir"] == "lo"]
        if loop:
            out.append("loopback_blocked")
            explained.update(loop)
        if any(p["dir"] == "dnat" for p in rfail):
            out.append("nat_missing")
            explained.update(p["id"] for p in rfail if p["dir"] == "dnat")
        rest = [p for p in rfail if p["id"] not in explained]
        if rest and not _ESTABLISHED.search(script) and _DROP_DEFAULT.search(script):
            out.append("return_traffic_blocked")
            rest = []
        if any(p["dir"] == "out" for p in rest):
            out.append("egress_blocked")
            rest = [p for p in rest if p["dir"] != "out"]
        if rest:
            out.append("required_service_blocked")
        if not out:
            out.append("other_broken")
    if not out and (rfail or fpass):
        out.append("other_broken")
    return list(dict.fromkeys(out))


def primary(cats: list[str]) -> str | None:
    for c in PRIORITY:
        if c in cats:
            return c
    return None
