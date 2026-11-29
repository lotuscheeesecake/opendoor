"""Package for a second human coder of the failure categories (no Docker, no network).

    python scripts/make_second_coder.py

Half of the items are answers the first coder also coded (for agreement between two people), half are answers no person
has coded (for a score of the fixed labeller that the human codes could not have influenced). Per model and language,
PER_HALF of each, drawn with a fixed seed and shuffled together; the coder is not told which is which.
Both halves show answers as scored in results/scored/isolated.jsonl; first-coder answers whose script, errors or label
differ there from what that coder saw are left out of the draw.

The codebook is results/taxonomy/human/CODEBOOK.md with only the practical instructions replaced: what the categories
mean is word for word what the first coder read.

Writes results/taxonomy/human2/ (CODEBOOK.md, CODEBOOK.html, coding_sheet.html, send_to_coder.zip) and
results/taxonomy/human2_key/ (key.json, meta.json; never send these). Refuses to draw a second time.
"""
import hashlib
import html
import json
import random
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_human_sample import GROUPS, PAGE  # noqa: E402
from opendoor.intent import Intent  # noqa: E402

RUN = "results/scored/isolated.jsonl"
SEEN_RUN = "results/scored/frozen.jsonl"     # what the first coder's sheet was made from
PER_HALF = 3
SEED = 20261129
KEY = ("model", "lang", "prompt_id", "intent")

INTRO = """# Codebook for human coding of failed firewall policies

## What you are doing
Each item shows what a user asked for, the firewall policy a language model wrote (as our tool ran it) and the errors
printed while loading it. You tick every problem you see. We then compare your ticks with another person's and with a
program's labels. We want **your own** judgement: there is no score for you, and disagreeing is useful.

Please **work alone**: do not discuss the items with anyone until you have sent your file back, and do not ask an AI
about them. You need to be able to read iptables and nftables rules; looking up the manuals of those two tools is fine.

## How to code
1. Unzip the files, then double-click `coding_sheet.html` to open it in a web browser (Chrome, Edge or Firefox). It
   works without internet. Leave the coder name as `human2`; do not type your real name or put it in a note.
2. For each item read the request, then the errors, then the policy. Tick **all** categories that apply.
3. Ticks are saved in that browser as you go. Press **Download my codes** whenever you stop, and again at the end. If
   you change computer or browser, use **Load saved file** to continue from your last download.
4. When all 96 are done, send back the newest downloaded file (`codes_human2.json`; the browser may add a number such
   as `(1)`).

Every item in the sheet is known to be wrong in at least one way by an automatic checker, but you may still tick
`none_of_these` if you cannot find a problem. Tick `unsure` rather than skipping. A rough guess is 2 to 3 minutes an
item, so 3 to 5 hours in all; any number of sittings is fine.

"""


def codebook() -> str:
    old = Path("results/taxonomy/human/CODEBOOK.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    return INTRO + old[old.index("## What every request implies"):]


def to_html(md: str) -> str:
    """The little Markdown the codebook uses: headings, paragraphs, lists, tables, bold and code."""
    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)

    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.split("\n")
        while lines and lines[0].startswith("#"):
            n = len(lines[0]) - len(lines[0].lstrip("#"))
            out.append(f"<h{n}>{inline(lines.pop(0)[n:].strip())}</h{n}>")
        if not lines:
            continue
        if lines[0].startswith("|"):
            rows = [[inline(c.strip()) for c in ln.strip().strip("|").split("|")] for ln in lines if not ln.startswith("|---")]
            out.append("<table><tr>" + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>")
        elif re.match(r"(- |\d+\. )", lines[0]):
            tag = "ul" if lines[0].startswith("- ") else "ol"
            items = []
            for ln in lines:
                m = re.match(r"(?:- |\d+\. )(.*)", ln)
                if m:
                    items.append(m.group(1))
                else:
                    items[-1] += " " + ln.strip()
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Codebook</title><style>'
            'body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:24px auto;padding:0 16px;color:#111;background:#fff}'
            'table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px 8px;text-align:left;vertical-align:top}'
            'code{background:#f0f2f4;padding:1px 4px;border-radius:3px}</style></head><body>' + "\n".join(out) + "</body></html>\n")


def records(path):
    with open(path, encoding="utf-8") as f:
        return {tuple(r[k] for k in KEY): r for r in map(json.loads, filter(str.strip, f))}


def errors(r):
    load = r.get("load") or {}
    err = (load.get("stderr") or "").strip()
    return (("(loading timed out)\n" + err) if load.get("timed_out") else err)[:4000]


def keys(path):
    return {h: tuple(v[k] for k in KEY) for h, v in json.loads(Path(path).read_text(encoding="utf-8")).items()}


def draw():
    now, seen = records(RUN), records(SEEN_RUN)
    first = keys("results/taxonomy/human_key/key.json")
    used = set(first.values()) | set(keys("results/taxonomy/manual_key/key.json").values())
    pools = {"shared": defaultdict(list), "fresh": defaultdict(list)}
    for hid, k in first.items():
        a, b = now[k], seen[k]
        if a["label"] != "correct" and all(a.get(f) == b.get(f) for f in ("script", "label")) and errors(a) == errors(b):
            pools["shared"][k[:2]].append((k, hid))
    for k, r in now.items():
        if not r.get("truncated") and "got" in r and r["label"] != "correct" and k not in used:
            pools["fresh"][k[:2]].append((k, None))
    rng = random.Random(SEED)
    pick = []
    for half in ("shared", "fresh"):
        for stratum in sorted(pools[half]):
            pick += rng.sample(sorted(pools[half][stratum], key=lambda x: x[0]), PER_HALF)
    rng.shuffle(pick)
    return now, pick


def main():
    out, keyd = Path("results/taxonomy/human2"), Path("results/taxonomy/human2_key")
    if (out / "coding_sheet.html").exists():
        sys.exit(f"{out}/coding_sheet.html exists; not drawing a second sample")
    now, pick = draw()
    items, key = [], {}
    for n, (k, first_id) in enumerate(pick, 1):
        hid, r = f"M{n:03d}", now[k]
        it = Intent.load(Path("bench/intents") / f"{r['intent']}.yaml")
        items.append({"id": hid, "lang": r["lang"], "request": it.request, "script": r["script"], "errors": errors(r)})
        key[hid] = dict(zip(KEY, k)) | {"first_coder_item": first_id}
    blob = json.dumps(items).replace("</", "<\\/")
    sheet = hashlib.sha256(blob.encode()).hexdigest()[:10]
    assert PAGE.count("human1") == 3
    page = (PAGE.replace("human1", "human2").replace("__GROUPS__", json.dumps(GROUPS))
            .replace("__SHEET__", sheet).replace("__ITEMS__", blob))
    out.mkdir(parents=True, exist_ok=True)
    keyd.mkdir(parents=True, exist_ok=True)
    md = codebook()
    files = {"CODEBOOK.md": md, "CODEBOOK.html": to_html(md), "coding_sheet.html": page}
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    with zipfile.ZipFile(out / "send_to_coder.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("CODEBOOK.html", "coding_sheet.html"):
            z.write(out / name, name)
    (keyd / "key.json").write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8", newline="\n")
    lab = Path("src/opendoor/taxonomy.py").read_bytes().replace(b"\r\n", b"\n")
    meta = {"run": RUN, "seed": SEED, "per_stratum_per_half": PER_HALF, "items": len(items), "sheet_id": sheet,
            "shared_with_first_coder": sum(v["first_coder_item"] is not None for v in key.values()),
            "labeller_sha256_lf": hashlib.sha256(lab).hexdigest()}
    (keyd / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
