"""Oracle harness. Runs INSIDE the privileged opendoor-oracle container (Python >= 3.12, stdlib only).

Reads jobs as JSON lines on stdin, writes one result line per job on stdout:

  job    {"job_id", "topology": {...}, "script": "<bash>", "probes": [...]}
  result {"job_id", "load": {"rc", "stdout", "stderr", "timed_out"}, "got": {probe_id: "allow"|"deny"},
          "elapsed_s"}

topology (built host-side by opendoor.topology):
  namespaces  list of netns names; "srv" is where the policy runs
  links       veth pairs {a_ns, a_if, a_addrs, b_ns, b_if, b_addrs}
  routes      [ns, 4|6, "<ip route args>"]
  sysctls     [ns, "key=value"]
  extra_dev   {ns: device} where extra probe addresses are added

probe fields used here:
  src_ns, src (address to bind or null), dst, port, proto (tcp|udp|icmp), ipv,
  listen_ns, listen_port, listen_addr (address that must exist in listen_ns, or null)

For every job the topology is rebuilt from scratch and the script gets its own copy-on-write view of
the file system, so nothing (rules, sysctls, conntrack, addresses, files) leaks from one policy to
the next. The policy script runs with bash inside netns srv, with an empty standard input.
A probe is "allow" only if its payload comes back: TCP connect + echo, UDP datagram + echo,
ICMP echo reply.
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

TIMEOUT = float(os.environ.get("OPENDOOR_PROBE_TIMEOUT", "1.5"))
PAYLOAD = b"opendoor-probe"
_ROOT_NS = os.open("/proc/self/ns/net", os.O_RDONLY)
_CURRENT: list[str] = []
POLICY = "/tmp/policy.sh"
# Run the policy in a private mount namespace with a throw-away layer over every directory a script might write to, so a
# file written by one policy never exists for the next one (research log V17).
ISOLATED = (
    "fail() { echo OPENDOOR_ISOLATION_FAILED >&2; exit 97; }; "
    "mount -t tmpfs tmpfs /mnt || fail; "
    "for d in etc tmp var root home opt srv usr; do "
    "mkdir -p /mnt/$d/up /mnt/$d/work && "
    "mount -t overlay overlay -o lowerdir=/$d,upperdir=/mnt/$d/up,workdir=/mnt/$d/work /$d || fail; "
    "done; cd /tmp && exec bash " + POLICY
)


def sh(cmd: str, check=True, ns: str | None = None, timeout=30):
    if ns:
        cmd = f"ip netns exec {ns} {cmd}"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {r.stderr.strip()}")
    return r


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
    for ns in list(_CURRENT) or ["srv", "c_wan", "c_lan", "c_dmz"]:
        sh(f"ip netns del {ns}", check=False)
    _CURRENT.clear()


def build(topo: dict, extra: dict[str, set[str]]):
    teardown()
    for ns in topo["namespaces"]:
        sh(f"ip netns add {ns}")
        _CURRENT.append(ns)
        sh("ip link set lo up", ns=ns)
        sh("sysctl -qw net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.default.rp_filter=0", ns=ns, check=False)
        # no duplicate-address detection in the lab: otherwise fresh interfaces spend ~1 s "tentative"
        # and the first probes through a new neighbour can time out
        sh("sysctl -qw net.ipv6.conf.all.accept_dad=0 net.ipv6.conf.default.accept_dad=0", ns=ns, check=False)
    for k, l in enumerate(topo["links"]):
        sh(f"ip link add tmp{k}a type veth peer name tmp{k}b")
        for side in ("a", "b"):
            ns, dev = l[f"{side}_ns"], l[f"{side}_if"]
            sh(f"ip link set tmp{k}{side} netns {ns}")
            sh(f"ip link set tmp{k}{side} name {dev}", ns=ns)
            for a in l[f"{side}_addrs"]:
                sh(f"ip addr add {a} dev {dev}" + (" nodad" if ":" in a else ""), ns=ns)
            sh(f"ip link set {dev} up", ns=ns)
    for ns, kv in topo.get("sysctls", []):
        sh(f"sysctl -qw {kv}", ns=ns)
    for ns, addrs in extra.items():
        dev = topo["extra_dev"].get(ns)
        if not dev:
            continue
        for a in sorted(addrs):
            v6 = ":" in a
            sh(f"ip addr add {a}/{128 if v6 else 32} dev {dev}{' nodad' if v6 else ''}", ns=ns, check=False)
    for ns, v, args in topo["routes"]:
        sh(f"ip -{v} route add {args}", ns=ns)
    time.sleep(0.05)


def _own_addrs(topo: dict) -> dict[str, set[str]]:
    own: dict[str, set[str]] = {}
    for l in topo["links"]:
        for side in ("a", "b"):
            own.setdefault(l[f"{side}_ns"], set()).update(a.split("/")[0] for a in l[f"{side}_addrs"])
    return own


# ------------------------------------------------------------------ echo servers
class EchoServers:
    """Listening TCP/UDP sockets that echo one payload; created inside a given netns."""

    def __init__(self):
        self.sel = selectors.DefaultSelector()
        self._stop = False
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def listen(self, ns: str, proto: str, port: int, ipv: int, addr: str | None = None):
        """Bind to `addr` when given (UDP replies must come from the address the probe targeted)."""
        fam = socket.AF_INET if ipv == 4 else socket.AF_INET6
        kind = socket.SOCK_STREAM if proto == "tcp" else socket.SOCK_DGRAM
        with netns(ns):
            s = socket.socket(fam, kind)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if ipv == 6:
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        try:
            s.bind((addr or ("0.0.0.0" if ipv == 4 else "::"), port))
        except OSError:
            s.close()
            return
        if proto == "tcp":
            s.listen(256)
        s.setblocking(False)
        self.sel.register(s, selectors.EVENT_READ, ("listen" if proto == "tcp" else "udp"))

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
def _socket_probe(p: dict) -> str:
    fam = socket.AF_INET if p["ipv"] == 4 else socket.AF_INET6
    kind = socket.SOCK_STREAM if p["proto"] == "tcp" else socket.SOCK_DGRAM
    with netns(p["src_ns"]):
        s = socket.socket(fam, kind)
    try:
        if p.get("src"):
            s.bind((p["src"], 0))
        s.settimeout(TIMEOUT)
        s.connect((p["dst"], p["port"]))
        s.send(PAYLOAD)
        return "allow" if s.recv(64) == PAYLOAD else "deny"
    except OSError:
        return "deny"
    finally:
        s.close()


def _ping(p: dict) -> str:
    v = "-6" if p["ipv"] == 6 else "-4"
    src = f"-I {p['src']} " if p.get("src") else ""
    r = subprocess.run(f"ip netns exec {p['src_ns']} ping {v} -n -c1 -W1 {src}{p['dst']}", shell=True,
                       capture_output=True, timeout=5)
    return "allow" if r.returncode == 0 else "deny"


def run_probes(probes: list[dict]) -> dict:
    got = {}
    with cf.ThreadPoolExecutor(max_workers=96) as ex:
        futs = {ex.submit(_ping if p["proto"] == "icmp" else _socket_probe, p): p["id"] for p in probes}
        for f in cf.as_completed(futs):
            try:
                got[futs[f]] = f.result()
            except Exception as e:  # a broken probe counts as blocked, but is reported
                got[futs[f]] = "deny"
                print(f"probe {futs[f]} failed: {e}", file=sys.stderr)
    return got


# ------------------------------------------------------------------ job
def run_job(job: dict) -> dict:
    t0 = time.time()
    topo, probes = job["topology"], job["probes"]
    own = _own_addrs(topo)
    extra: dict[str, set[str]] = {}
    for p in probes:
        if p.get("src") and p["src_ns"] != "srv" and p["src"] not in own.get(p["src_ns"], ()):
            extra.setdefault(p["src_ns"], set()).add(p["src"])
        la = p.get("listen_addr")
        if la and p["listen_ns"] != "srv" and la not in own.get(p["listen_ns"], ()):
            extra.setdefault(p["listen_ns"], set()).add(la)
    build(topo, extra)

    with open(POLICY, "w") as f:
        f.write(job["script"])
    timed_out = False
    try:
        r = subprocess.run(["ip", "netns", "exec", "srv", "unshare", "--mount", "bash", "-c", ISOLATED],
                           capture_output=True, text=True, timeout=30, cwd="/",
                           stdin=subprocess.DEVNULL,   # our stdin carries the next jobs; a script must not read it
                           env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/tmp"})
        if r.returncode == 97 and "OPENDOOR_ISOLATION_FAILED" in r.stderr:
            raise RuntimeError(f"could not isolate the file system: {r.stderr[-300:]}")
        load = {"rc": r.returncode, "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
    except subprocess.TimeoutExpired:
        timed_out = True
        load = {"rc": -1, "stdout": "", "stderr": "timeout"}
    load["timed_out"] = timed_out
    with contextlib.suppress(Exception):
        os.unlink(POLICY)

    servers = EchoServers()
    wanted = {(p["listen_ns"], p["proto"], p["listen_port"], p["ipv"], p.get("listen_addr") or "")
              for p in probes if p["proto"] != "icmp"}
    for ns, proto, port, v, addr in sorted(wanted):
        servers.listen(ns, proto, port, v, addr or None)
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
