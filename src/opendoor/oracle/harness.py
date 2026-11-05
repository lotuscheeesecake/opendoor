"""Oracle harness. Runs INSIDE the privileged opendoor-oracle container (Python >= 3.12, stdlib only).

Reads jobs as JSON lines on stdin, writes one result line per job on stdout:

  job    {"job_id", "interfaces": ["wan"] | ["wan","lan"], "script": "<bash>", "probes": [...]}
  result {"job_id", "load": {"rc", "stdout", "stderr", "timed_out"}, "got": {probe_id: "allow"|"deny"},
          "elapsed_s"}

For every job the topology is rebuilt from scratch, so nothing (rules, sysctls, conntrack,
addresses) leaks from one policy to the next:

  netns srv     the protected host; eth0 (wan) and optionally eth1 (lan)
  netns c_wan   upstream router + every internet source address used by the probes
  netns c_lan   office LAN clients (two-interface scenarios only)

The policy script runs with bash inside netns srv. A probe is "allow" only if its payload comes
back: TCP connect + echo, UDP datagram + echo, ICMP echo reply.
"""
from __future__ import annotations

import concurrent.futures as cf
import contextlib
import json
import os
import selectors
import socket
import subprocess
import sys
import threading
import time

WAN = {"if": "eth0", "peer_if": "wan0", "v4": "198.51.100.10/24", "v6": "2001:db8:a::10/64",
       "peer_v4": "198.51.100.1/24", "peer_v6": "2001:db8:a::1/64"}
LAN = {"if": "eth1", "peer_if": "lan0", "v4": "10.20.0.10/16", "v6": "fd00:20::10/64",
       "peer_v4": "10.20.0.1/16", "peer_v6": "fd00:20::1/64"}
TIMEOUT = float(os.environ.get("OPENDOOR_PROBE_TIMEOUT", "0.8"))
PAYLOAD = b"opendoor-probe"


def sh(cmd: str, check=True, ns: str | None = None, timeout=30, **kw):
    if ns:
        cmd = f"ip netns exec {ns} {cmd}"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout, **kw)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {r.stderr.strip()}")
    return r


_ROOT_NS = os.open("/proc/self/ns/net", os.O_RDONLY)


@contextlib.contextmanager
def netns(name: str):
    fd = os.open(f"/run/netns/{name}", os.O_RDONLY)
    try:
        os.setns(fd, os.CLONE_NEWNET)
        yield
    finally:
        os.setns(_ROOT_NS, os.CLONE_NEWNET)
        os.close(fd)


# ------------------------------------------------------------------ topology
def teardown():
    for ns in ("srv", "c_wan", "c_lan"):
        sh(f"ip netns del {ns}", check=False)


def build(interfaces: list[str], sources: dict[str, set[str]]):
    teardown()
    for ns in ["srv"] + [f"c_{i}" for i in interfaces]:
        sh(f"ip netns add {ns}")
        sh("ip link set lo up", ns=ns)
        sh("sysctl -qw net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.default.rp_filter=0", ns=ns, check=False)
    for name in interfaces:
        c = WAN if name == "wan" else LAN
        peer = f"c_{name}"
        sh(f"ip link add tmp_{name}_s type veth peer name tmp_{name}_c")
        sh(f"ip link set tmp_{name}_s netns srv")
        sh(f"ip link set tmp_{name}_c netns {peer}")
        sh(f"ip link set tmp_{name}_s name {c['if']}", ns="srv")
        sh(f"ip link set tmp_{name}_c name {c['peer_if']}", ns=peer)
        sh(f"ip addr add {c['v4']} dev {c['if']}", ns="srv")
        sh(f"ip -6 addr add {c['v6']} dev {c['if']} nodad", ns="srv")
        sh(f"ip addr add {c['peer_v4']} dev {c['peer_if']}", ns=peer)
        sh(f"ip -6 addr add {c['peer_v6']} dev {c['peer_if']} nodad", ns=peer)
        sh(f"ip link set {c['if']} up", ns="srv")
        sh(f"ip link set {c['peer_if']} up", ns=peer)
        for a in sorted(sources.get(name, ())):
            pre = "/32" if ":" not in a else "/128"
            extra = " nodad" if ":" in a else ""
            sh(f"ip addr add {a}{pre} dev {c['peer_if']}{extra}", ns=peer, check=False)
    sh(f"ip route add default via {WAN['peer_v4'].split('/')[0]}", ns="srv")
    sh(f"ip -6 route add default via {WAN['peer_v6'].split('/')[0]}", ns="srv")
    time.sleep(0.05)


# ------------------------------------------------------------------ echo servers
class EchoServers:
    """Listening TCP/UDP sockets that echo one payload; created inside a given netns."""

    def __init__(self):
        self.sel = selectors.DefaultSelector()
        self.socks = []
        self._stop = False
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def listen(self, ns: str, proto: str, port: int, ipv: int):
        fam = socket.AF_INET if ipv == 4 else socket.AF_INET6
        kind = socket.SOCK_STREAM if proto == "tcp" else socket.SOCK_DGRAM
        with netns(ns):
            s = socket.socket(fam, kind)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if ipv == 6:
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        try:
            s.bind(("0.0.0.0" if ipv == 4 else "::", port))
        except OSError:
            s.close()
            return
        if proto == "tcp":
            s.listen(256)
        s.setblocking(False)
        self.sel.register(s, selectors.EVENT_READ, ("listen" if proto == "tcp" else "udp"))
        self.socks.append(s)

    def start(self):
        self.thread.start()

    def _loop(self):
        while not self._stop:
            for key, _ in self.sel.select(timeout=0.05):
                s, role = key.fileobj, key.data
                try:
                    if role == "listen":
                        c, _ = s.accept()
                        c.setblocking(False)
                        self.sel.register(c, selectors.EVENT_READ, "conn")
                    elif role == "conn":
                        data = s.recv(4096)
                        if data:
                            s.sendall(data)
                        self.sel.unregister(s)
                        s.close()
                    else:
                        data, addr = s.recvfrom(4096)
                        s.sendto(data, addr)
                except OSError:
                    with contextlib.suppress(Exception):
                        if role == "conn":
                            self.sel.unregister(s)
                            s.close()

    def close(self):
        self._stop = True
        self.thread.join(timeout=1)
        for key in list(self.sel.get_map().values()):
            with contextlib.suppress(Exception):
                key.fileobj.close()
        self.sel.close()


# ------------------------------------------------------------------ probes
def _probe_sock(p: dict):
    """Create the client socket for a probe in the right namespace. Returns (sock, dst)."""
    fam = socket.AF_INET if p["ipv"] == 4 else socket.AF_INET6
    kind = socket.SOCK_STREAM if p["proto"] == "tcp" else socket.SOCK_DGRAM
    if p["dir"] == "in":
        ns, bind, dst = f"c_{p['iface']}", p["remote"], p["host"]
    elif p["dir"] == "out":
        ns, bind, dst = "srv", None, p["remote"]
    else:  # loopback
        ns, bind, dst = "srv", None, p["host"]
    with netns(ns):
        s = socket.socket(fam, kind)
    if bind:
        s.bind((bind, 0))
    return s, (dst, p["port"])


def _run_socket_probe(s: socket.socket, dst, proto: str) -> str:
    s.settimeout(TIMEOUT)
    try:
        s.connect(dst)
        s.send(PAYLOAD)
        data = s.recv(64)
        return "allow" if data == PAYLOAD else "deny"
    except OSError:
        return "deny"
    finally:
        s.close()


def _ping(p: dict) -> str:
    v = "-6" if p["ipv"] == 6 else "-4"
    if p["dir"] == "in":
        cmd = f"ip netns exec c_{p['iface']} ping {v} -n -c1 -W1 -I {p['remote']} {p['host']}"
    else:
        cmd = f"ip netns exec srv ping {v} -n -c1 -W1 {p['remote']}"
    r = subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
    return "allow" if r.returncode == 0 else "deny"


def run_probes(probes: list[dict]) -> dict:
    got = {}
    sock_jobs = []
    for p in probes:
        if p["proto"] == "icmp":
            continue
        try:
            s, dst = _probe_sock(p)
            sock_jobs.append((p["id"], s, dst, p["proto"]))
        except OSError as e:
            got[p["id"]] = "deny"
            print(f"probe {p['id']} setup failed: {e}", file=sys.stderr)
    with cf.ThreadPoolExecutor(max_workers=96) as ex:
        futs = {ex.submit(_run_socket_probe, s, dst, proto): pid for pid, s, dst, proto in sock_jobs}
        futs.update({ex.submit(_ping, p): p["id"] for p in probes if p["proto"] == "icmp"})
        for f in cf.as_completed(futs):
            got[futs[f]] = f.result()
    return got


# ------------------------------------------------------------------ job
def run_job(job: dict) -> dict:
    t0 = time.time()
    probes = job["probes"]
    sources: dict[str, set[str]] = {}
    for p in probes:
        if p["dir"] == "in":
            sources.setdefault(p["iface"], set()).add(p["remote"])
    for name in job["interfaces"]:
        c = WAN if name == "wan" else LAN
        own = {c["peer_v4"].split("/")[0], c["peer_v6"].split("/")[0]}
        sources[name] = sources.get(name, set()) - own
    build(job["interfaces"], sources)

    # policy load
    path = "/tmp/policy.sh"
    with open(path, "w") as f:
        f.write(job["script"])
    timed_out = False
    try:
        r = subprocess.run(["ip", "netns", "exec", "srv", "bash", path], capture_output=True, text=True,
                           timeout=30, cwd="/tmp", env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/tmp"})
        load = {"rc": r.returncode, "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
    except subprocess.TimeoutExpired:
        timed_out = True
        load = {"rc": -1, "stdout": "", "stderr": "timeout"}
    load["timed_out"] = timed_out
    with contextlib.suppress(Exception):
        os.unlink(path)

    # echo servers
    servers = EchoServers()
    want = set()
    for p in probes:
        if p["proto"] == "icmp":
            continue
        if p["dir"] == "in" or p["dir"] == "lo":
            want.add(("srv", p["proto"], p["port"], p["ipv"]))
        else:
            want.add(("c_wan", p["proto"], p["port"], p["ipv"]))
    for ns, proto, port, v in sorted(want):
        servers.listen(ns, proto, port, v)
    servers.start()
    try:
        got = run_probes(probes)
    finally:
        servers.close()
    teardown()
    return {"job_id": job["job_id"], "load": load, "got": got, "elapsed_s": round(time.time() - t0, 2)}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        job = json.loads(line)
        try:
            res = run_job(job)
        except Exception as e:  # report and continue with the next job
            teardown()
            res = {"job_id": job.get("job_id"), "error": f"{type(e).__name__}: {e}"}
        sys.stdout.write(json.dumps(res) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
