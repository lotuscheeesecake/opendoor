"""How much over-permission does probe sampling miss? Test every source against every port a policy mentions.

The boundary probes (opendoor.partition) pair ports with source addresses by random choice, up to a cap. A rule that
opens one port to one address can therefore go untried. This check takes every answer that was not labelled
over-permissive and sends the combinations that were not sent: each address or prefix written in the policy or the
intent (plus a few ordinary sources), against each port written in either, TCP and UDP. Expected results come from the
intent, as always. It does not change any stored score.

  python scripts/pairing_check.py --work DIR --shard 0/4     run (Docker; resumable; one file per shard in DIR)
  python scripts/pairing_check.py --work DIR --report FILE   summarise into a report (JSON), no Docker needed
  add --control (with its own DIR) to run the 400 reference policies instead; nothing should get through

Covers the free-text answers (results/scored/isolated.jsonl), the final policies of the repair episodes and the
compiled structured-intent policies. scripts/apply_pairing.py turns the report into corrected result files.
Still not covered: ports or addresses that appear in neither place (for example behind an nft variable), source ports,
ICMP types, rate limits, forwarding on single-host scenarios, and outbound rules.
"""
import argparse
import hashlib
import ipaddress as ip
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from opendoor import gateway as gw  # noqa: E402
from opendoor import partition as part  # noqa: E402
from opendoor.compile import COMPILERS  # noqa: E402
from opendoor.extract import _drop_unwritten_loads  # noqa: E402
from opendoor.intent import ANY, Intent, load_intents  # noqa: E402
from opendoor.oracle.runner import Oracle, make_job  # noqa: E402
from opendoor.probes import PUBLIC_V4_H, PUBLIC_V6_H, _inside, _usable, _wire_host, make_probes  # noqa: E402
from opendoor.structured import compile_both, parse  # noqa: E402
from repair_io import episodes  # noqa: E402

CANDIDATES = ("correct", "broken")      # only these can turn out to be over-permissive as well
RUN = "results/scored/isolated.jsonl"


# ---------------------------------------------------------------- which policies
def targets(control: bool = False):
    """Yield (who, intent id, script, recorded label). The control set is our own reference policy for every intent
    and language: correct by construction, so any connection it lets through would be a fault of this check."""
    if control:
        for it in load_intents("bench/intents"):
            for lang in ("iptables", "nftables"):
                yield {"set": "reference", "lang": lang}, it.id, COMPILERS[lang](it, frozenset()), "correct"
        return
    for line in open(RUN, encoding="utf-8"):
        r = json.loads(line)
        if r["label"] in CANDIDATES and r.get("script"):
            yield ({"set": "free", "model": r["model"], "lang": r["lang"], "prompt_id": r["prompt_id"]},
                   r["intent"], r["script"], r["label"])
    for arm in ("cex", "control"):
        for (model, lang, iid), e in sorted(episodes(arm).items()):
            if e["final_heldout"]["label"] in CANDIDATES:
                yield ({"set": f"repair_{arm}", "model": model, "lang": lang}, iid,
                       _drop_unwritten_loads(e["final_script"]), e["final_heldout"]["label"])
    for f in sorted(Path("results/structured").glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            todo = [lang for lang in ("iptables", "nftables") if r.get(lang, {}).get("label") in CANDIDATES]
            if not todo:
                continue
            it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
            reply = json.loads(Path("results/raw_structured", r["model"], f"{r['intent']}.json").read_text(encoding="utf-8"))
            compiled = compile_both(parse(reply["text"], it)["intent"])
            for lang in todo:
                yield ({"set": "structured", "model": r["model"], "lang": lang}, r["intent"],
                       compiled[lang].split("\n", 2)[2], r[lang]["label"])


# ---------------------------------------------------------------- which probes
def _ports(it: Intent, script: str) -> list[int]:
    ports = {x for r in part.policy_ports(script) for x in r}
    flows = list(it.inbound) + list(getattr(it, "forward", None) or [])
    ports |= {f.port for f in flows if f.port}
    ports |= {d["port"] for d in (getattr(it, "dnat", None) or [])}
    return sorted(ports)


def _nets(it: Intent, script: str) -> list[str]:
    specs = [f.remote for f in it.inbound]
    for f in getattr(it, "forward", None) or []:
        specs += [f.src, f.dst]
    return list(dict.fromkeys([c for c in specs if c not in ("internet", "lan", "dmz", ANY)] + part.policy_nets(script)))


def _points(net: str) -> list[str]:
    n = ip.ip_network(net, strict=False)
    return _inside(str(n), 2, "heldout")


def host_pairs(it: Intent, script: str, have: list[dict]) -> list[dict]:
    seen = {(p["dir"], p["proto"], p["port"], p["remote"], p["ipv"]) for p in have}
    out = []
    for v in (4, 6):
        srcs = [a for c in _nets(it, script) if ip.ip_network(c, strict=False).version == v for a in _points(c)]
        srcs.append((PUBLIC_V4_H if v == 4 else PUBLIC_V6_H)[0])
        if "lan" in it.interfaces:
            srcs.append("10.20.3.3" if v == 4 else "fd00:20::33")
        for src in dict.fromkeys(srcs):
            if not _usable(it, src):
                continue
            for port in _ports(it, script):
                for proto in ("tcp", "udp"):
                    if ("in", proto, port, src, v) in seen or it.allows_in(proto, port, src, v):
                        continue
                    p = {"dir": "in", "proto": proto, "port": port, "remote": src, "ipv": v,
                         "iface": it.iface_for(src), "host": it.host_addr(v, it.iface_for(src)),
                         "expect": "deny", "kind": "forbidden", "reason": "pairing", "severity": 0.0}
                    _wire_host(p)
                    out.append(p)
    return out


def gateway_pairs(it: Intent, script: str, have: list[dict]) -> list[dict]:
    seen = {(p["src"], p["dst"], p["proto"], p["port"]) for p in have if p["dir"] != "out"}
    wan4 = gw.ROUTER["wan"][0]
    out = []
    for v in (4, 6):
        nets = [c for c in _nets(it, script) if ip.ip_network(c, strict=False).version == v]
        points = [a for c in nets for a in _points(c) if a not in gw.ROUTER_ADDRS]
        defaults = [gw.INET_SRC[v][0], gw.LAN_HOSTS[v][0], gw.DMZ_HOSTS["web"][v == 6]]
        pool = {"internet": [gw.INET_DST[v]], "lan": [gw.LAN_HOSTS[v][0]],
                "dmz": [gw.DMZ_HOSTS["web"][v == 6], gw.DMZ_HOSTS["dns"][v == 6]]}
        for a in points:
            if ip.ip_network(a).version == v and gw.zone_of(a) in ("lan", "dmz"):
                pool[gw.zone_of(a)].append(a)
        for src in dict.fromkeys(points + defaults):
            sz = gw.zone_of(src)
            if sz == "router":
                continue
            dsts = [gw.ROUTER["wan" if sz == "internet" else sz][v == 6]]
            for dz, hosts in pool.items():
                if dz != sz and not (v == 4 and sz == "internet" and dz in ("lan", "dmz")):
                    dsts += hosts
            for dst in dict.fromkeys(dsts):
                dz = gw.zone_of(dst)
                for port in _ports(it, script):
                    for proto in ("tcp", "udp"):
                        if (src, dst, proto, port) in seen:
                            continue
                        if dst == wan4 and sz == "internet" and gw.dnat_target(it, proto, port, src):
                            continue
                        if dz == "router":
                            if it.allows_in(proto, port, src, v):
                                continue
                            extra = {"dir": "in", "listen_ns": "srv", "listen_addr": None}
                        else:
                            if gw.allows_fwd(it, src, dst, proto, port, v):
                                continue
                            extra = {"dir": "fwd", "listen_ns": gw.NS[dz], "listen_addr": dst}
                        out.append({"proto": proto, "port": port, "ipv": v, "remote": src, "src": src,
                                    "src_ns": gw.NS[sz], "dst": dst, "listen_port": port, "reason": "pairing",
                                    "expect": "deny", "kind": "forbidden", "severity": 0.0, **extra})
    return out


def extra_probes(it: Intent, script: str) -> list[dict]:
    have = make_probes(it, script, "heldout")
    build = gateway_pairs if getattr(it, "kind", "host") == "gateway" else host_pairs
    out = build(it, script, have)
    for i, p in enumerate(out):
        p["id"] = i
    return out


def job_id(intent: str, script: str) -> str:
    return f"{intent}|{hashlib.sha256(script.encode()).hexdigest()[:20]}"


# ---------------------------------------------------------------- run and report
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--report")
    ap.add_argument("--control", action="store_true", help="run the reference policies instead of model answers")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    done = {}
    for f in work.glob("*.jsonl"):
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["job_id"]] = r
    wanted = {job_id(iid, script): (iid, script) for _, iid, script, _ in targets(a.control)}

    if a.report:
        missing = set(wanted) - set(done)
        if missing:
            sys.exit(f"{len(missing)} of {len(wanted)} jobs are not run yet")
        checked, found = {}, []
        for who, iid, script, label in targets(a.control):
            res = done[job_id(iid, script)]
            c = checked.setdefault(who["set"], {"policies": 0, "correct": 0, "broken": 0, "correct_now_over": 0,
                                                "broken_now_over": 0, "extra_probes": 0})
            c["policies"] += 1
            c[label] += 1
            c["extra_probes"] += res["n_extra"]
            if res["passed"]:
                c[f"{label}_now_over"] += 1
                found.append({**who, "intent": iid, "label": label, "n_passed": len(res["passed"]),
                              "passed": res["passed"]})
        out = {"distinct_jobs": len(wanted), "by_set": checked, "found": found}
        Path(a.report).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(checked, indent=1))
        return

    k, n = map(int, a.shard.split("/"))
    todo = [j for j in sorted(wanted)[k::n] if j not in done]
    print(f"{len(todo)} jobs in shard {a.shard} ({len(wanted)} distinct in total)", flush=True)
    intents, jobs, probes_of = {}, [], {}
    with open(work / f"shard{k}.jsonl", "a", encoding="utf-8") as fh:
        for j in todo:
            iid, script = wanted[j]
            if iid not in intents:
                intents[iid] = Intent.load(Path("bench/intents") / f"{iid}.yaml")
            probes = extra_probes(intents[iid], script)
            if not probes:
                fh.write(json.dumps({"job_id": j, "n_extra": 0, "passed": []}) + "\n")
                continue
            probes_of[j] = probes
            jobs.append(make_job(j, intents[iid], script, probes))
        fh.flush()
        t0 = time.time()
        left = {job["job_id"]: job for job in jobs}
        with Oracle() as oracle:
            def results():
                try:
                    yield from oracle.run(list(left.values()))
                except RuntimeError as e:
                    print(f"batch failed ({str(e)[-100:]!r}); running remaining jobs one at a time", flush=True)
                    for job in list(left.values()):
                        yield from oracle.run([job])
            for i, res in enumerate(results(), 1):
                if "got" not in res:
                    raise RuntimeError(f"oracle error in {res['job_id']}: {res.get('error')}")
                left.pop(res["job_id"])
                passed = [{f: p.get(f) for f in ("dir", "ipv", "proto", "port", "src", "dst")}
                          for p in probes_of[res["job_id"]] if res["got"].get(str(p["id"]), ["d"])[0] == "a"]
                fh.write(json.dumps({"job_id": res["job_id"], "n_extra": len(probes_of[res["job_id"]]),
                                     "passed": passed}) + "\n")
                fh.flush()
                if i % 100 == 0:
                    print(f"  {i}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
