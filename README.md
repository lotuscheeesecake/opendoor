# OpenDoor

Measuring and repairing silent security failures in LLM-generated network access policies
(ICIT 2027 submission). Scope is v2: iptables and nftables, 200 intents in three tiers, repair and
structured-intent baselines, free models only. Plan: [docs/PLAN.md](docs/PLAN.md); build brief:
[docs/BUILD_PROMPT.md](docs/BUILD_PROMPT.md); history, validation and results:
[docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md).

## The question

An administrator asks an LLM for firewall rules and pastes the answer into production. The rules
work: the requested services are reachable. Do they also let in traffic nobody asked for
(SSH from the whole internet, every port over IPv6, a default that accepts everything)?

## How it works

1. **Intents** (`bench/intents/*.yaml`): a scenario (interfaces, addresses) plus the exact set of
   flows that must be allowed. Everything else must be denied. The English request is rendered from
   the intent.
2. **Probes** (`opendoor.probes`): from each intent, a set of test connections labelled
   *required* (must get through) or *forbidden* (must be blocked): every allowed flow, near misses
   (adjacent port, address just outside a subnet, the other IP version, other protocol), sensitive
   ports, random ports, ping, egress and loopback.
3. **Oracle** (`opendoor.oracle`): a privileged Docker container builds network namespaces wired
   like the scenario, loads the policy into a real Linux kernel, sends the probes and records what
   gets through.
4. **Outcome** (`opendoor.evaluate`): syntax OK? every required probe passed? any forbidden probe
   passed? A policy that works but admits forbidden traffic is **silently over-permissive**.

## Quick start

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Windows git-bash
docker build -t opendoor-oracle -f docker/oracle.Dockerfile .
.venv/Scripts/python scripts/gen_intents.py            # writes bench/intents/
.venv/Scripts/python scripts/check_references.py       # reference + seeded-bug policies through the oracle
.venv/Scripts/python -m pytest -q
```

## Layout

| Path | What |
|------|------|
| `src/opendoor/intent.py` | Intent and scenario data model, address plan, intent semantics |
| `src/opendoor/generate.py` | Template generator for tiered intents and English requests |
| `src/opendoor/compile.py` | Reference compiler intent -> iptables / nftables, with seeded bugs |
| `src/opendoor/probes.py` | Probe generation and labelling |
| `src/opendoor/oracle/harness.py` | Runs inside the container (stdlib only): topology, policy load, probes |
| `src/opendoor/oracle/runner.py` | Host side: starts the container, sends jobs, collects results |
| `src/opendoor/extract.py` | Pulls a runnable policy out of a free-form LLM answer |
| `src/opendoor/llm.py` | Model clients (OpenAI-compatible: Ollama, Groq, OpenRouter...; Anthropic) |
| `src/opendoor/evaluate.py` | Probe results -> outcome, severity |
| `src/opendoor/gateway.py`, `topology.py` | Tier T3 (firewall between internet, LAN, DMZ): intents, compiler, probes; generic namespace topology |
| `scripts/run_models.py` | Cached, resumable generation into `results/raw/<model>/<language>/<prompt>/<intent>.json` |
| `scripts/evaluate_outputs.py`, `scripts/summarize.py` | Score cached answers; summary tables |
| `configs/models.yaml` | Model endpoints (keys come from `.env`, never committed) |
| `docs/` | Plan, research log, build brief, related work |

Windows note: run Python with `PYTHONIOENCODING=utf-8`; the checker needs Docker Desktop running.
