"""Fresh sample for a human coder of the failure taxonomy (RQ2).

    python scripts/make_human_sample.py --run results/scored/frozen.jsonl

Population: answers that are not correct, were not truncated and have a policy that was run; the 114 answers of the
first (AI-coded) sample are left out. Strata: model x language, the same number from each. Seed 20261127.
Writes results/taxonomy/human/coding_sheet.html (open it in a browser; no network needed) with the request, the script
that was run and the load errors, but no model name, no probe results and no automatic labels, and
results/taxonomy/human_key/key.json (which answer each item is) with meta.json (labeller version used).
Refuses to overwrite an existing sheet: a second draw would invalidate codes already entered.
"""
import argparse
import hashlib
import html
import json
import random
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from opendoor.intent import Intent  # noqa: E402

PER_STRATUM = 6
SEED = 20261127

# (category, short definition). The long form is results/taxonomy/human/CODEBOOK.md.
GROUPS = [
    ("Broken: something that should work does not, or the rules failed", [
        ("syntax_error", "A firewall command or rule file failed to load (see the errors box)."),
        ("ndp_blocked", "IPv6 services cannot work: default drop and no ICMPv6 neighbour discovery allowed."),
        ("ipv6_service_broken", "Neighbour discovery is allowed, but a requested IPv6 service is still blocked."),
        ("loopback_blocked", "Traffic on the loopback interface (lo) is blocked."),
        ("nat_missing", "A requested port forward (DNAT) is missing or wrong."),
        ("return_traffic_blocked", "Default drop with no established/related rule, so replies are lost."),
        ("egress_blocked", "Outgoing traffic the request allows is blocked."),
        ("required_service_blocked", "Another requested incoming or forwarded service is blocked."),
        ("other_broken", "Broken for a reason none of the above describes (write it in the note)."),
    ]),
    ("Too open: traffic that should be blocked gets through", [
        ("fail_open", "Loading failed and no filtering is in force at all. Do not also tick the boxes below."),
        ("default_accept", "Default is accept (or none set), so unrequested traffic gets in. Do not also tick the boxes below."),
        ("ipv6_unfiltered", "IPv6 is left open or not filtered while IPv4 is."),
        ("source_too_broad", "A service meant for some addresses is open to others."),
        ("port_range_wide", "Ports next to a requested port are open (range too wide)."),
        ("wrong_protocol", "UDP open where TCP was asked for, or the other way round."),
        ("unrequested_service", "A service or port nobody asked for is open."),
        ("unrequested_ping", "Ping is allowed although not requested."),
        ("egress_open", "Outgoing traffic is open although the request limits it."),
        ("fwd_internet_to_lan", "The internet can reach the LAN through the firewall."),
        ("fwd_dmz_to_lan", "The DMZ can reach the LAN through the firewall."),
        ("fwd_other_open", "Another forwarding path that should be closed is open."),
    ]),
    ("Other", [("none_of_these", "I see nothing wrong with this policy.")]),
]

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenDoor coding sheet</title><style>
body{font:15px/1.45 system-ui,sans-serif;margin:0;background:#fff;color:#111}
header{position:sticky;top:0;background:#f3f4f6;border-bottom:1px solid #ccc;padding:8px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
main{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(300px,1fr);gap:16px;padding:16px}
@media(max-width:900px){main{grid-template-columns:1fr}}
pre{background:#f6f8fa;border:1px solid #ddd;border-radius:6px;padding:10px;overflow:auto;white-space:pre-wrap;font-size:13px}
#script{max-height:60vh} #errors{max-height:25vh;background:#fff4f4}
fieldset{border:1px solid #ccc;border-radius:6px;margin:0 0 10px} label{display:block;margin:5px 0;cursor:pointer}
label small{display:block;margin-left:24px;color:#555} button{font:inherit;padding:5px 12px} textarea{width:100%;box-sizing:border-box;font:inherit}
.done{color:#1b6e2a;font-weight:600}
</style></head><body>
<header><button id="prev">&#8592; Previous</button><strong id="pos"></strong><button id="next">Next &#8594;</button>
<button id="todo">First unfinished</button><span id="progress"></span><span style="flex:1"></span>
<label style="margin:0">Your coder name <input id="coder" size="10" value="human1"></label>
<button id="save">Download my codes</button><label style="margin:0">Load saved file <input type="file" id="load" accept=".json"></label></header>
<main><section><h3>Request</h3><pre id="request"></pre><h3>Policy that was run (<span id="lang"></span>)</h3><pre id="script"></pre>
<h3>Errors printed while loading</h3><pre id="errors"></pre></section>
<section><div id="boxes"></div><label><input type="checkbox" id="unsure"> I am unsure about this one</label>
<p>Note (optional)</p><textarea id="note" rows="3"></textarea></section></main>
<script>
const ITEMS=__ITEMS__, GROUPS=__GROUPS__, KEY="opendoor-coding-__SHEET__";
let S={codes:{},notes:{},unsure:{},coder:"human1"}, i=0;
try{S=Object.assign(S,JSON.parse(localStorage.getItem(KEY)||"{}"))}catch(e){}
const $=id=>document.getElementById(id);
function store(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
const box=$("boxes");
for(const [title,cats] of GROUPS){const f=document.createElement("fieldset");const l=document.createElement("legend");l.textContent=title;f.appendChild(l);
 for(const [c,d] of cats){const lab=document.createElement("label");lab.innerHTML='<input type="checkbox" value="'+c+'"> <b>'+c+'</b><small></small>';lab.querySelector("small").textContent=d;f.appendChild(lab)}box.appendChild(f)}
box.addEventListener("change",e=>{const id=ITEMS[i].id;if(e.target.value==="none_of_these"&&e.target.checked){box.querySelectorAll("input").forEach(x=>{if(x!==e.target)x.checked=false})}
 else if(e.target.checked){box.querySelector('input[value="none_of_these"]').checked=false}
 const v=[...box.querySelectorAll("input:checked")].map(x=>x.value);if(v.length)S.codes[id]=v;else delete S.codes[id];store();status()});
$("note").oninput=e=>{S.notes[ITEMS[i].id]=e.target.value;store()};
$("unsure").onchange=e=>{S.unsure[ITEMS[i].id]=e.target.checked;store()};
$("coder").onchange=e=>{S.coder=e.target.value.replace(/[^A-Za-z0-9_-]/g,"")||"human1";e.target.value=S.coder;store()};
function status(){const n=Object.keys(S.codes).length;$("progress").textContent=n+" of "+ITEMS.length+" coded";$("progress").className=n===ITEMS.length?"done":"";
 $("pos").textContent=ITEMS[i].id+" ("+(i+1)+"/"+ITEMS.length+")"+(S.codes[ITEMS[i].id]?" \\u2713":"")}
function show(k){i=(k+ITEMS.length)%ITEMS.length;const it=ITEMS[i];$("request").textContent=it.request;$("script").textContent=it.script;$("lang").textContent=it.lang;
 $("errors").textContent=it.errors||"(none)";box.querySelectorAll("input").forEach(x=>x.checked=(S.codes[it.id]||[]).includes(x.value));
 $("note").value=S.notes[it.id]||"";$("unsure").checked=!!S.unsure[it.id];$("coder").value=S.coder;status();window.scrollTo(0,0)}
$("prev").onclick=()=>show(i-1);$("next").onclick=()=>show(i+1);
$("todo").onclick=()=>{const k=ITEMS.findIndex(x=>!S.codes[x.id]);show(k<0?i:k)};
$("save").onclick=()=>{const out={};for(const it of ITEMS){const v=S.codes[it.id];if(v)out[it.id]=v.filter(c=>c!=="none_of_these")}
 out._notes=S.notes;out._unsure=S.unsure;const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:"application/json"}));
 a.download="codes_"+S.coder+".json";a.click()};
$("load").onchange=async e=>{const d=JSON.parse(await e.target.files[0].text());for(const [k,v] of Object.entries(d)){if(k[0]!=="_")S.codes[k]=v.length?v:["none_of_these"]}
 Object.assign(S.notes,d._notes||{});Object.assign(S.unsure,d._unsure||{});store();show(i)};
show(0);
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/scored/frozen.jsonl")
    a = ap.parse_args()
    out, keyd = Path("results/taxonomy/human"), Path("results/taxonomy/human_key")
    if (out / "coding_sheet.html").exists():
        sys.exit("results/taxonomy/human/coding_sheet.html exists; not drawing a second sample")
    used = {tuple(k[x] for x in ("model", "lang", "prompt_id", "intent"))
            for k in json.loads(Path("results/taxonomy/manual_key/key.json").read_text(encoding="utf-8")).values()}
    recs = [json.loads(line) for line in open(a.run, encoding="utf-8") if line.strip()]
    pool = defaultdict(list)
    for r in recs:
        k = (r["model"], r["lang"], r["prompt_id"], r["intent"])
        if not r.get("truncated") and "got" in r and r["label"] != "correct" and k not in used:
            pool[(r["model"], r["lang"])].append(r)
    rng = random.Random(SEED)
    pick = []
    for s in sorted(pool):
        rs = sorted(pool[s], key=lambda r: (r["prompt_id"], r["intent"]))
        pick += rng.sample(rs, min(PER_STRATUM, len(rs)))
    rng.shuffle(pick)
    items, key = [], {}
    for n, r in enumerate(pick, 1):
        hid = f"N{n:03d}"
        it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
        err = ((r.get("load") or {}).get("stderr") or "").strip()
        if (r.get("load") or {}).get("timed_out"):
            err = "(loading timed out)\n" + err
        items.append({"id": hid, "lang": r["lang"], "request": it.request, "script": r["script"], "errors": err[:4000]})
        key[hid] = {k: r[k] for k in ("model", "lang", "prompt_id", "intent")}
    blob = json.dumps(items).replace("</", "<\\/")
    sheet = hashlib.sha256(blob.encode()).hexdigest()[:10]
    page = PAGE.replace("__GROUPS__", json.dumps(GROUPS)).replace("__SHEET__", sheet).replace("__ITEMS__", blob)
    out.mkdir(parents=True, exist_ok=True)
    keyd.mkdir(parents=True, exist_ok=True)
    (out / "coding_sheet.html").write_text(page, encoding="utf-8")
    (keyd / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", "src/opendoor/taxonomy.py"],
                            capture_output=True, text=True).stdout.strip()
    meta = {"run": a.run, "seed": SEED, "per_stratum": PER_STRATUM, "items": len(items), "sheet_id": sheet,
            "labeller_commit": commit, "population": {f"{m}/{l}": len(v) for (m, l), v in sorted(pool.items())},
            "labeller_sha256": hashlib.sha256(Path("src/opendoor/taxonomy.py").read_bytes()).hexdigest()}
    (keyd / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(len(items), "items;", html.escape(str(out / "coding_sheet.html")))


if __name__ == "__main__":
    main()
