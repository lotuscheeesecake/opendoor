"""The second coder's package: nothing in it gives the answers away, and the scoring pairs the right items."""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from check_coder_files import likeness, sheet_order, tick_order  # noqa: E402
from score_second_coder import anonymise, report  # noqa: E402

TAX = ROOT / "results" / "taxonomy"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def items(page):
    start = page.index("const ITEMS=") + len("const ITEMS=")
    return json.JSONDecoder().raw_decode(page[start:])[0]


def test_sample_halves_and_what_is_sent():
    key, first = load(TAX / "human2_key" / "key.json"), load(TAX / "human_key" / "key.json")
    new = items((TAX / "human2" / "coding_sheet.html").read_text(encoding="utf-8"))
    old = {i["id"]: i for i in items((TAX / "human" / "coding_sheet.html").read_text(encoding="utf-8"))}
    assert [i["id"] for i in new] == list(key) and len(key) == 96
    assert all(set(i) == {"id", "lang", "request", "script", "errors"} for i in new)
    coded = {tuple(v.values()) for v in first.values()}
    shared = 0
    for i in new:
        v = dict(key[i["id"]])
        was = v.pop("first_coder_item")
        if was:
            shared += 1
            assert first[was] == v
            assert {k: old[was][k] for k in ("script", "errors", "request")} == {k: i[k] for k in ("script", "errors", "request")}
        else:
            assert tuple(v.values()) not in coded
    assert shared == 48


def test_zip_holds_only_the_sheet_and_codebook():
    z = TAX / "human2" / "send_to_coder.zip"      # not committed, so absent in a fresh clone
    if z.exists():
        assert sorted(zipfile.ZipFile(z).namelist()) == ["CODEBOOK.html", "coding_sheet.html"]


def test_file_checks_see_tick_order_and_copied_notes():
    order = sheet_order((TAX / "human2" / "coding_sheet.html").read_text(encoding="utf-8"))
    assert order.index("ndp_blocked") < order.index("loopback_blocked")
    data = {"M001": ["ndp_blocked", "loopback_blocked"], "M002": ["loopback_blocked", "ndp_blocked"], "M003": ["ndp_blocked"]}
    assert tick_order(data, order) == {"answers_with_two_or_more_ticks": 2, "not_in_sheet_order": 1}
    key = {"M001": {"first_coder_item": "N001"}, "M002": {"first_coder_item": "N002"}}
    one = {"N001": ["ndp_blocked"], "N002": ["fail_open"], "_notes": {"N001": "no ICMPv6", "N002": "whole file fails"}}
    two = {"M001": ["ndp_blocked"], "M002": [], "_notes": {"M001": "no ICMPv6", "M002": "nothing loads"}}
    got = likeness(one, two, key)
    assert (got["shared_answers"], got["same_set_of_ticks"], got["identical_notes"]) == (2, 1, 1)


def test_scoring_pairs_shared_items_and_drops_notes():
    key = {"M001": {"first_coder_item": "N007"}, "M002": {"first_coder_item": None}}
    second = anonymise({"M001": ["ndp_blocked"], "M002": ["fail_open"], "N007": ["egress_open"],
                        "_notes": {"M001": "my name"}, "_unsure": {"M002": True}}, key)
    assert second == {"M001": ["ndp_blocked"], "M002": ["fail_open"], "_unsure": {"M002": True}}
    text = "\n".join(report(second, {"N007": ["ndp_blocked"]}, key, {"M001": [], "M002": ["fail_open"]}, True))
    assert "coder 1 vs coder 2 (1 shared answers)" in text and "(1): blind" in text
    assert "identical: 1/1" in text.split("## Two people")[1].split("## ")[0]
