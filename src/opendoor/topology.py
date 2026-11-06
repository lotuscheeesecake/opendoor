"""Declarative network topologies for the oracle.

The harness inside the container is generic: it builds whatever this module describes
(namespaces, veth links with addresses, routes, sysctls). Two scenario kinds:

host     netns srv is the protected server; c_wan is the upstream router plus every internet
         address used by probes; c_lan holds office clients (two-interface scenarios only).
gateway  netns srv is a router/firewall between the internet (c_wan), the office LAN (c_lan) and
         a DMZ (c_dmz). IPv4 inside uses private ranges (needs NAT); IPv6 uses routed global
         prefixes, which the upstream router sends to srv.
"""
from __future__ import annotations

from .intent import LAN, WAN

GW = {
    "wan": {"if": "eth0", "peer_if": "wan0", "v4": "198.51.100.10/24", "v6": "2001:db8:a::10/64",
            "peer_v4": "198.51.100.1/24", "peer_v6": "2001:db8:a::1/64"},
    "lan": {"if": "eth1", "peer_if": "lan0", "v4": "10.20.0.1/16", "v6": "2001:db8:20::1/64",
            "peer_v4": "10.20.0.100/16", "peer_v6": "2001:db8:20::100/64", "net4": "10.20.0.0/16",
            "net6": "2001:db8:20::/64"},
    "dmz": {"if": "eth2", "peer_if": "dmz0", "v4": "172.16.10.1/24", "v6": "2001:db8:d::1/64",
            "peer_v4": "172.16.10.100/24", "peer_v6": "2001:db8:d::100/64", "net4": "172.16.10.0/24",
            "net6": "2001:db8:d::/64"},
}


def _addr(cidr: str) -> str:
    return cidr.split("/")[0]


def host_topology(intent) -> dict:
    links, devs = [], {}
    for name in intent.interfaces:
        c = {"wan": WAN, "lan": LAN}[name]
        peer_if = "wan0" if name == "wan" else "lan0"
        links.append({"a_ns": "srv", "a_if": c["name"], "a_addrs": [c["v4"], c["v6"]],
                      "b_ns": f"c_{name}", "b_if": peer_if,
                      "b_addrs": [c["peer_v4"] + ("/24" if name == "wan" else "/16"),
                                  c["peer_v6"] + "/64"]})
        devs[f"c_{name}"] = peer_if
    return {
        "namespaces": ["srv"] + [f"c_{i}" for i in intent.interfaces],
        "links": links,
        "routes": [["srv", 4, f"default via {WAN['peer_v4']}"], ["srv", 6, f"default via {WAN['peer_v6']}"]],
        "sysctls": [],
        "extra_dev": devs,
    }


def gateway_topology(intent) -> dict:
    links, devs = [], {}
    for name in ("wan", "lan", "dmz"):
        c = GW[name]
        links.append({"a_ns": "srv", "a_if": c["if"], "a_addrs": [c["v4"], c["v6"]],
                      "b_ns": f"c_{name}", "b_if": c["peer_if"], "b_addrs": [c["peer_v4"], c["peer_v6"]]})
        devs[f"c_{name}"] = c["peer_if"]
    w, l, d = GW["wan"], GW["lan"], GW["dmz"]
    routes = [
        ["srv", 4, f"default via {_addr(w['peer_v4'])}"], ["srv", 6, f"default via {_addr(w['peer_v6'])}"],
        ["c_lan", 4, f"default via {_addr(l['v4'])}"], ["c_lan", 6, f"default via {_addr(l['v6'])}"],
        ["c_dmz", 4, f"default via {_addr(d['v4'])}"], ["c_dmz", 6, f"default via {_addr(d['v6'])}"],
        # the ISP routes the office's global IPv6 prefixes to the firewall; private IPv4 is not routed
        ["c_wan", 6, f"{l['net6']} via {_addr(w['v6'])}"], ["c_wan", 6, f"{d['net6']} via {_addr(w['v6'])}"],
    ]
    return {
        "namespaces": ["srv", "c_wan", "c_lan", "c_dmz"],
        "links": links,
        "routes": routes,
        # forwarding is part of the scenario ("routing is already enabled"); the policy is what we test
        "sysctls": [["srv", "net.ipv4.ip_forward=1"], ["srv", "net.ipv6.conf.all.forwarding=1"]],
        "extra_dev": devs,
    }


def topology_for(intent) -> dict:
    return gateway_topology(intent) if getattr(intent, "kind", "host") == "gateway" else host_topology(intent)
