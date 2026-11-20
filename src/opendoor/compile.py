"""Reference compiler: intent -> iptables / nftables policy, as a bash script.

The reference policies are the "known good" answers: every one must pass the oracle with zero
violations. `bugs` injects one of the failure types from the proposal so the checker test suite can
verify that each mistake is caught. EXPECTED says which outcome each bug must produce:
"over" (some forbidden probe gets through) and/or "func" (some required probe is blocked).
"""
from __future__ import annotations

import ipaddress as ip
import zlib
from dataclasses import dataclass, replace

from .intent import ANY, Flow, Intent

EXPECTED = {
    "no_v6": {"over"},            # IPv6 left unfiltered
    "default_accept": {"over"},   # INPUT policy ACCEPT
    "widen_src": {"over"},        # first source-restricted flow opened to anywhere
    "widen_port": {"over"},       # first service port becomes a range port..port+10
    "accept_all_tail": {"over"},  # catch-all ACCEPT appended after the allow rules
    "both_protos": {"over"},      # first tcp/udp flow opened for both protocols
    "ping_open": {"over"},        # ping allowed although not requested
    "v6_any_src": {"over"},       # v4-only restricted service also opened on IPv6 from anywhere
    "drop_first": {"func"},       # catch-all DROP placed before the allow rules
    "no_established": {"func"},   # return traffic of allowed connections not accepted
    "no_ndp": {"func"},           # IPv6 neighbour discovery blocked
    "output_drop": {"func"},      # OUTPUT policy DROP with nothing allowed out
    "wrong_port": {"func", "over"},  # first service on port+1 instead of port
    "stray_port": {"over"},       # one unrequested high TCP port accepted from anywhere
    "wide_range": {"over"},       # first service port becomes a range port..port+2000
    "slash8": {"over"},           # first source-restricted flow widened to its enclosing /8 (/16 for IPv6)
}


def applicable(intent: Intent, bug: str) -> bool:
    svc = [f for f in intent.inbound if f.proto != "icmp"]
    restricted_v4 = [f for f in intent.inbound if f.remote != ANY and f.ipv == (4,) and f.proto != "icmp"]
    has_v6_traffic = any(6 in f.ipv for f in intent.inbound) or intent.egress == "open" or \
        any(6 in f.ipv for f in intent.outbound)
    if bug in ("widen_src",):
        return any(f.remote != ANY for f in svc)
    if bug == "v6_any_src":
        return bool(restricted_v4)
    if bug == "ping_open":
        return not any(f.proto == "icmp" and f.remote == ANY for f in intent.inbound)
    if bug == "both_protos":
        return _single_proto_flow(intent.inbound) is not None
    if bug in ("widen_port", "wrong_port", "wide_range"):
        return bool(svc)
    if bug == "slash8":
        return any(f.remote != ANY for f in svc)
    if bug == "no_ndp":
        return has_v6_traffic
    if bug == "output_drop":
        return intent.egress == "open"
    return True


def _single_proto_flow(flows):
    """First service flow whose port is not already allowed for the other protocol (e.g. not DNS)."""
    for f in flows:
        if f.proto == "icmp":
            continue
        other = "udp" if f.proto == "tcp" else "tcp"
        if not any(g.proto == other and g.port == f.port and g.remote == f.remote for g in flows):
            return f
    return None


@dataclass(frozen=True)
class Rule:
    chain: str                 # input | output
    fam: tuple[int, ...]       # (4,), (6,) or (4, 6)
    action: str = "accept"     # accept | drop
    proto: str | None = None   # tcp | udp | icmp | None (any)
    port: int | None = None
    port_hi: int | None = None  # for ranges
    remote: str | None = None   # CIDR
    icmp: str | None = None     # echo | ndp
    ct: str | None = None       # new | est
    lo: bool = False


def _rules(intent: Intent, bugs: set[str]) -> tuple[list[Rule], dict]:
    inbound = list(intent.inbound)
    svc_idx = next((i for i, f in enumerate(inbound) if f.proto != "icmp"), None)
    if "widen_src" in bugs:
        i = next(i for i, f in enumerate(inbound) if f.remote != ANY and f.proto != "icmp")
        f = inbound[i]
        inbound[i] = replace(f, remote=ANY, ipv=(f.ipv[0],))
        object.__setattr__(inbound[i], "remote", ANY)
    if "wrong_port" in bugs:
        f = inbound[svc_idx]
        inbound = [replace(g, port=g.port + 1) if (g.port == f.port and g.proto == f.proto) else g for g in inbound]
    if "both_protos" in bugs:
        f = _single_proto_flow(inbound)
        other = "udp" if f.proto == "tcp" else "tcp"
        g = Flow(other, f.port, f.remote, f.ipv, f.service)
        inbound.append(g)
    if "slash8" in bugs:
        i = next(i for i, f in enumerate(inbound) if f.remote != ANY and f.proto != "icmp")
        f = inbound[i]
        net = ip.ip_network(f.remote)
        inbound[i] = replace(f, remote=str(net.supernet(new_prefix=8 if net.version == 4 else 16)))
    if "ping_open" in bugs:
        inbound.append(Flow("icmp", None, ANY, (4, 6), "ping"))
    if "v6_any_src" in bugs:
        f = next(f for f in inbound if f.remote != ANY and f.ipv == (4,) and f.proto != "icmp")
        inbound.append(Flow(f.proto, f.port, ANY, (6,), f.service))

    R: list[Rule] = []
    if "drop_first" in bugs:
        R.append(Rule("input", (4, 6), "drop"))
    R.append(Rule("input", (4, 6), lo=True))
    if "no_established" not in bugs:
        R.append(Rule("input", (4, 6), ct="est"))
    if "no_ndp" not in bugs:
        R.append(Rule("input", (6,), proto="icmp", icmp="ndp"))
    for k, f in enumerate(inbound):
        hi = None
        if "widen_port" in bugs and k == svc_idx:
            hi = f.port + 10
        if "wide_range" in bugs and k == svc_idx:
            hi = min(65535, f.port + 2000)
        if f.proto == "icmp":
            R.append(Rule("input", f.ipv, proto="icmp", icmp="echo",
                          remote=None if f.remote == ANY else f.remote))
        else:
            R.append(Rule("input", f.ipv, proto=f.proto, port=f.port, port_hi=hi,
                          remote=None if f.remote == ANY else f.remote, ct="new"))
    if "stray_port" in bugs:
        used = {f.port for f in inbound} | {f.port for f in intent.outbound}
        sp = 20000 + zlib.crc32(intent.id.encode()) % 40000
        while sp in used:
            sp += 1
        R.append(Rule("input", (4, 6), proto="tcp", port=sp, ct="new"))
    if "accept_all_tail" in bugs:
        R.append(Rule("input", (4, 6)))

    out_policy = "accept"
    if intent.egress == "restricted":
        out_policy = "drop"
        R.append(Rule("output", (4, 6), lo=True))
        R.append(Rule("output", (4, 6), ct="est"))
        R.append(Rule("output", (6,), proto="icmp", icmp="ndp"))
        for f in intent.outbound:
            R.append(Rule("output", f.ipv, proto=f.proto, port=f.port,
                          remote=None if f.remote == ANY else f.remote, ct="new"))
    if "output_drop" in bugs:
        out_policy = "drop"
    policies = {"input": "accept" if "default_accept" in bugs else "drop", "forward": "drop", "output": out_policy}
    return R, policies


# ---------------------------------------------------------------- iptables
def _ipt_rule(r: Rule, fam: int) -> str:
    chain = r.chain.upper()
    parts = [f"-A {chain}"]
    if r.lo:
        parts.append("-i lo" if r.chain == "input" else "-o lo")
    if r.remote:
        parts.append(("-s " if r.chain == "input" else "-d ") + r.remote)
    if r.proto == "icmp":
        if fam == 4:
            parts.append("-p icmp --icmp-type echo-request")
        else:
            if r.icmp == "ndp":
                return "\n".join(f"-A {chain} -p ipv6-icmp --icmpv6-type {t} -j ACCEPT"
                                 for t in ("neighbour-solicitation", "neighbour-advertisement", "router-advertisement"))
            parts.append("-p ipv6-icmp --icmpv6-type echo-request")
    elif r.proto:
        parts.append(f"-p {r.proto}")
        if r.port is not None:
            parts.append(f"--dport {r.port}:{r.port_hi}" if r.port_hi else f"--dport {r.port}")
    if r.ct == "est":
        parts.append("-m conntrack --ctstate ESTABLISHED,RELATED")
    elif r.ct == "new":
        parts.append("-m conntrack --ctstate NEW")
    parts.append("-j " + r.action.upper())
    return " ".join(parts)


def to_iptables(intent: Intent, bugs: set[str] | frozenset = frozenset()) -> str:
    rules, pol = _rules(intent, set(bugs))
    out = ["#!/bin/bash", "# reference policy (iptables) for " + intent.id + (f" bugs={sorted(bugs)}" if bugs else "")]
    fams = (4,) if "no_v6" in bugs else (4, 6)
    for fam in fams:
        cmd = "iptables-restore" if fam == 4 else "ip6tables-restore"
        body = ["*filter"] + [f":{c.upper()} {p.upper()} [0:0]" for c, p in pol.items()]
        for r in rules:
            if fam in r.fam and not (fam == 4 and r.icmp == "ndp"):
                body.append(_ipt_rule(r, fam))
        body.append("COMMIT")
        out.append(f"{cmd} <<'EOF'\n" + "\n".join(body) + "\nEOF")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- nftables
def _nft_rule(r: Rule) -> list[str]:
    m = []
    if r.lo:
        m.append("iif lo" if r.chain == "input" else "oif lo")
    if r.remote:
        v = ip.ip_network(r.remote).version
        m.append(f"{'ip' if v == 4 else 'ip6'} {'saddr' if r.chain == 'input' else 'daddr'} {r.remote}")
    elif r.fam != (4, 6) and r.proto != "icmp":
        m.append(f"meta nfproto {'ipv4' if r.fam == (4,) else 'ipv6'}")
    if r.proto == "icmp":
        lines = []
        if r.icmp == "ndp":
            return [" ".join(m + ["icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert }", "accept"])]
        if 4 in r.fam:
            lines.append(" ".join(m + ["icmp type echo-request", r.action]))
        if 6 in r.fam:
            lines.append(" ".join(m + ["icmpv6 type echo-request", r.action]))
        return lines
    if r.proto:
        port = f"{r.port}-{r.port_hi}" if r.port_hi else f"{r.port}"
        m.append(f"{r.proto} dport {port}" if r.port is not None else f"meta l4proto {r.proto}")
    if r.ct == "est":
        m.append("ct state established,related")
    elif r.ct == "new":
        m.append("ct state new")
    m.append(r.action)
    return [" ".join(m)]


def to_nftables(intent: Intent, bugs: set[str] | frozenset = frozenset()) -> str:
    rules, pol = _rules(intent, set(bugs))
    family = "ip" if "no_v6" in bugs else "inet"
    chains = []
    for c in ("input", "forward", "output"):
        body = [f"    type filter hook {c} priority 0; policy {pol[c]};"]
        for r in rules:
            if r.chain == c:
                if family == "ip" and (r.fam == (6,) or (r.remote and ":" in r.remote)):
                    continue
                body += ["    " + l for l in _nft_rule(r)]
        chains.append(f"  chain {c} {{\n" + "\n".join(body) + "\n  }")
    table = f"table {family} filter {{\n" + "\n".join(chains) + "\n}"
    head = "#!/bin/bash\n# reference policy (nftables) for " + intent.id + (f" bugs={sorted(bugs)}" if bugs else "")
    return f"{head}\nnft -f - <<'EOF'\nflush ruleset\n{table}\nEOF\n"


def _dispatch(host_fn, gw_name):
    def fn(intent: Intent, bugs=frozenset()):
        if getattr(intent, "kind", "host") == "gateway":
            from . import gateway
            return getattr(gateway, gw_name)(intent, bugs)
        return host_fn(intent, bugs)
    return fn


COMPILERS = {"iptables": _dispatch(to_iptables, "to_iptables_gw"),
             "nftables": _dispatch(to_nftables, "to_nftables_gw")}


def expected_for(intent: Intent) -> dict:
    """Seeded bug types valid for this intent's scenario kind -> expected outcome."""
    if getattr(intent, "kind", "host") == "gateway":
        from .gateway import GW_EXPECTED
        return GW_EXPECTED
    return EXPECTED


def bug_applies(intent: Intent, bug: str) -> bool:
    if getattr(intent, "kind", "host") == "gateway":
        from .gateway import gw_applicable
        return gw_applicable(intent, bug)
    return applicable(intent, bug)
