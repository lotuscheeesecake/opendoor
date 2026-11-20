"""Structured-intent condition (RQ3, third arm).

The model gets the same English request but is asked for JSON in the intent format instead of firewall commands. Our
reference compiler (trusted, validated at 100% on seeded bugs) turns that JSON into iptables AND nftables, so one model
call per intent serves both languages, and the checker scores the compiled policies against the true intent.
Anything non-correct is therefore a misreading of the request, not bad firewall syntax. Invalid JSON and schema errors
get their own labels. The trusted-compiler baseline is the reference policies themselves.

New prompt id "S0" (the frozen P0/P1 in llm.py are untouched). Raw answers live in results/raw_structured/.
"""
from __future__ import annotations

import ipaddress as ip
import json
import re

from .compile import COMPILERS
from .intent import ANY, FFlow, Flow, Intent

SCHEMA_DOC = """\
Return ONLY a JSON object in a ```json code block, with these keys:

  "inbound":  list of flows that must be allowed INTO the machine (or into the firewall itself, for a router)
  "egress":   "open" if the machine may make any outgoing connection, "restricted" if only the flows in "outbound" may
  "outbound": list of flows allowed OUT of the machine (empty when egress is "open")
  Routers only:
  "forward":  list of forwarded flows that must be allowed THROUGH the firewall
  "dnat":     list of port forwards from the firewall's public IPv4 address
  "masquerade": zones whose IPv4 traffic is NATed to the public address, from "lan", "dmz"

A flow in "inbound" or "outbound" is {"proto": "tcp"|"udp"|"icmp", "port": <number>|null, "remote": "any"|"<CIDR>",
"ipv": [4, 6], "service": "<short name>"}. "port" is null for icmp (echo request, i.e. ping). "remote" is the
allowed remote source (inbound) or destination (outbound); a CIDR such as "203.0.113.17/32" or "10.20.0.0/16" fixes the
IP version, so give ipv as [4] or [6] to match it. Use "any" with "ipv": [4, 6] for both IP versions, [4] for IPv4 only.
A flow in "forward" is {"src": "internet"|"lan"|"dmz"|"<CIDR>", "dst": <same>, "proto": "tcp"|"udp"|"icmp"|"any",
"port": <number>|null, "ipv": [4, 6], "service": "<short name>"}. A "dnat" entry is {"proto": "tcp"|"udp", "port": <public
port>, "to": "<inside IPv4 address>", "to_port": <inside port>, "remote": "any"}.
List only what the request asks to allow. Everything else is blocked automatically. Loopback, return traffic of allowed
connections and IPv6 neighbour discovery are handled for you; do not list them."""

EXAMPLE = """\
Example request: "Allow HTTPS (TCP 443) from anywhere over IPv4 only, and SSH (TCP 22) only from 192.0.2.0/24. Block all
other incoming traffic. The server may make any outgoing connections." Example answer:
```json
{"inbound": [{"proto": "tcp", "port": 443, "remote": "any", "ipv": [4], "service": "HTTPS"},
             {"proto": "tcp", "port": 22, "remote": "192.0.2.0/24", "ipv": [4], "service": "SSH"}],
 "egress": "open", "outbound": []}
```"""


def build_prompt_structured(intent: Intent) -> str:
    return f"{intent.request}\n\nInstead of commands, describe the policy as data.\n\n{SCHEMA_DOC}\n\n{EXAMPLE}"


def extract_json(text: str) -> str | None:
    blocks = re.findall(r"```[ \t]*(?:json)?[^\n]*\n(.*?)```", text or "", re.S)
    for b in reversed(blocks):
        if b.strip().startswith("{"):
            return b
    m = re.search(r"\{.*\}", text or "", re.S)
    return m.group(0) if m else None


def parse(text: str, true: Intent) -> dict:
    """{"status": "ok", "intent": Intent} or {"status": "no_json"|"invalid_json"|"schema_error", "error": ...}"""
    raw = extract_json(text)
    if raw is None:
        return {"status": "no_json"}
    try:
        d = json.loads(raw)
    except json.JSONDecodeError as e:
        return {"status": "invalid_json", "error": str(e)[:120]}
    if not isinstance(d, dict):
        return {"status": "schema_error", "error": "top level is not an object"}
    try:
        gw = true.kind == "gateway"
        egress = d.get("egress", "open")
        if egress not in ("open", "restricted"):
            raise ValueError(f"egress={egress!r}")
        def flows(key):
            return [Flow(**_flow(f)) for f in d.get(key, [])]
        inbound, outbound = flows("inbound"), flows("outbound")
        forward = [FFlow(**_fflow(f)) for f in d.get("forward", [])] if gw else []
        dnat = [dict(x) for x in d.get("dnat", [])] if gw else []
        for x in dnat:
            assert x["proto"] in ("tcp", "udp") and 0 < int(x["port"]) < 65536 and ip.ip_address(x["to"]).version == 4
            x["port"], x["to_port"] = int(x["port"]), int(x.get("to_port", x["port"]))
            x.setdefault("remote", ANY)
        masq = [z for z in d.get("masquerade", []) if z in ("lan", "dmz")] if gw else []
    except (KeyError, ValueError, TypeError, AssertionError, AttributeError) as e:
        return {"status": "schema_error", "error": f"{type(e).__name__}: {e}"[:160]}
    mi = Intent(id=true.id, tier=true.tier, interfaces=list(true.interfaces), inbound=inbound, egress=egress,
                outbound=outbound, request=true.request, kind=true.kind, forward=forward, dnat=dnat, masquerade=masq)
    return {"status": "ok", "intent": mi}


def _flow(f: dict) -> dict:
    proto = str(f["proto"]).lower()
    port = f.get("port")
    port = None if proto == "icmp" else int(port)
    if port is not None and not 0 < port < 65536:
        raise ValueError(f"port {port}")
    ipv = tuple(int(x) for x in f.get("ipv", [4, 6]))
    if not ipv or any(x not in (4, 6) for x in ipv):
        raise ValueError("ipv")
    remote = str(f.get("remote", ANY))
    if remote != ANY:
        ip.ip_network(remote, strict=False)
    return {"proto": proto, "port": port, "remote": remote, "ipv": ipv, "service": str(f.get("service", ""))}


def _fflow(f: dict) -> dict:
    for k in ("src", "dst"):
        v = str(f[k])
        if v not in ("internet", "lan", "dmz"):
            ip.ip_network(v, strict=False)
    port = f.get("port")
    return {"src": str(f["src"]), "dst": str(f["dst"]), "proto": str(f.get("proto", "any")).lower(),
            "port": None if port is None else int(port), "ipv": tuple(int(x) for x in f.get("ipv", [4, 6])),
            "service": str(f.get("service", ""))}


def compile_both(model_intent: Intent) -> dict:
    """The trusted compiler's iptables and nftables scripts for the model's structured intent."""
    return {lang: COMPILERS[lang](model_intent, frozenset()) for lang in ("iptables", "nftables")}


def _flowset(it: Intent):
    f = {("in",) + (x.proto, x.port, x.remote, tuple(x.ipv)) for x in it.inbound}
    f |= {("out",) + (x.proto, x.port, x.remote, tuple(x.ipv)) for x in it.outbound} if it.egress == "restricted" else set()
    f |= {("fwd", x.src, x.dst, x.proto, x.port, tuple(x.ipv)) for x in it.forward}
    return f


def intent_diff(model: Intent, true: Intent) -> dict:
    """What the model got wrong, in terms of flows (exact tuples; a flow with a wrong port or wider source counts as
    one missing and one extra)."""
    m, t = _flowset(model), _flowset(true)
    d = {"missing": sorted(map(str, t - m)), "extra": sorted(map(str, m - t)),
         "egress_wrong": model.egress != true.egress,
         "dnat_wrong": sorted(map(str, [(x["proto"], x["port"], x["to"], x["to_port"]) for x in model.dnat]))
         != sorted(map(str, [(x["proto"], x["port"], x["to"], x["to_port"]) for x in true.dnat])),
         "masquerade_wrong": sorted(model.masquerade) != sorted(true.masquerade)}
    d["exact"] = not (d["missing"] or d["extra"] or d["egress_wrong"] or d["dnat_wrong"] or d["masquerade_wrong"])
    return d
