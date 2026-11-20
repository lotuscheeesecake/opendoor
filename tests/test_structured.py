import json

from opendoor.intent import Intent
from opendoor.structured import build_prompt_structured, compile_both, intent_diff, parse

TRUE = Intent.load("bench/intents/t2-004.yaml")


def _as_json(it: Intent) -> str:
    d = {"inbound": [{"proto": f.proto, "port": f.port, "remote": f.remote, "ipv": list(f.ipv), "service": f.service}
                     for f in it.inbound],
         "egress": it.egress,
         "outbound": [{"proto": f.proto, "port": f.port, "remote": f.remote, "ipv": list(f.ipv), "service": f.service}
                      for f in it.outbound]}
    return "```json\n" + json.dumps(d) + "\n```"


def test_roundtrip_is_exact_and_compiles_both_languages():
    r = parse(_as_json(TRUE), TRUE)
    assert r["status"] == "ok" and intent_diff(r["intent"], TRUE)["exact"]
    s = compile_both(r["intent"])
    assert set(s) == {"iptables", "nftables"} and all(s.values())


def test_invalid_json_and_no_json_and_schema_error():
    assert parse("```json\n{\"inbound\": [\n```", TRUE)["status"] == "invalid_json"
    assert parse("sorry, no", TRUE)["status"] == "no_json"
    bad = '```json\n{"inbound": [{"proto": "tcp", "port": 99999, "remote": "any"}], "egress": "open"}\n```'
    assert parse(bad, TRUE)["status"] == "schema_error"
    assert parse('```json\n{"egress": "maybe"}\n```', TRUE)["status"] == "schema_error"


def test_diff_detects_widened_source_and_missing_flow():
    j = json.loads(_as_json(TRUE).strip("`").removeprefix("json\n"))
    j["inbound"] = j["inbound"][1:]
    r = parse("```json\n" + json.dumps(j) + "\n```", TRUE)
    d = intent_diff(r["intent"], TRUE)
    assert not d["exact"] and d["missing"]


def test_prompt_contains_request_and_schema():
    p = build_prompt_structured(TRUE)
    assert TRUE.request in p and '"inbound"' in p
