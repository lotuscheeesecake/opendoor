# OpenDoor

Measuring and repairing silent security failures in LLM-generated network access policies
(ICIT 2027 submission). Scope: iptables and nftables, 200 intents in three tiers, free-tier models,
counterexample-guided repair and structured-intent baselines. Build brief:
[docs/BUILD_PROMPT.md](docs/BUILD_PROMPT.md); history, validation, results and limitations:
[docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md) (section 6 holds the figures for the paper).

## The question

An administrator asks an LLM for firewall rules and runs the answer. The requested services work.
Does the policy also let in traffic nobody asked for (SSH from anywhere, every port over IPv6, a
default that accepts everything), or fail to load and leave the host open?

## How it works

1. **Intents** (`bench/intents/*.yaml`): a scenario plus the exact set of flows that must be allowed.
   Everything else must be denied. The English request is rendered from the intent.
2. **Probes** (`opendoor.probes`, `opendoor.partition`): test connections derived from the intent and
   from the boundaries in the generated policy, labelled *required*, *implicit* or *forbidden*. A
   *dev* set is used for repair feedback; a separate *held-out* set gives the final scores.
3. **Oracle** (`opendoor.oracle`): a privileged Docker container builds network namespaces, loads the
   policy into a real Linux kernel, sends the probes and records what gets through. Every policy gets
   fresh network namespaces, its own throw-away copy of the file system and an empty standard input.
4. **Labels** (`opendoor.evaluate`): `correct`, `silent_over` (everything requested works, something
   forbidden gets through), `broken`, `broken_and_over`, `no_policy`. `opendoor.taxonomy` adds
   failure categories.

Probing is finite: it is evidence, not a proof.

## Setup (Windows with Docker Desktop, Git Bash or PowerShell)

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements-lock.txt
docker build -t opendoor-oracle -f docker/oracle.Dockerfile .
.venv/Scripts/python -X utf8 -m pytest -q
```

Versions used: Python 3.14.7 on Windows 11; Docker Desktop 4.84.0 (engine 29.6.2), WSL2 kernel
6.18.33.2-microsoft-standard-WSL2; base image `python:3.12.7-slim-bookworm`
(`sha256:60d9996b6a8a3689d36db740b49f4327be3be09a21122bd02fb8895abb38b50d`) with iptables 1.8.9-2
(nf_tables backend), nftables 1.0.6-2+deb12u2, iproute2 6.1.0-3, conntrack 1:1.4.7-1+b2,
iputils-ping 3:20221126-1+deb12u1, procps 2:4.0.2-3. The Dockerfile does not pin the Debian
packages, so a later build may get newer ones. On Linux or macOS use `.venv/bin/` instead of
`.venv/Scripts/` (not tested).

To test a rebuilt image without replacing the old one, build it under another tag and set
`OPENDOOR_IMAGE` to that tag.

## Check the checker

```bash
.venv/Scripts/python -X utf8 scripts/check_references.py --limit 12 --bugs-per-intent 3 --split heldout --out results/repro_host.jsonl
.venv/Scripts/python -X utf8 scripts/check_references.py --tiers T3 --limit 4 --bugs-per-intent 3 --split heldout --out results/repro_t3.jsonl
```

Reference policies must be labelled correct and seeded bugs must be caught (96/96 and 32/32 checks,
a few minutes each). Leave out `--limit` for the full suites (hours).

## Reproduce the results

Tables and figures from the stored scores (no Docker, no network, a few minutes):

```bash
.venv/Scripts/python -X utf8 scripts/build_results.py                                    # isolated_*: failure categories, severity
.venv/Scripts/python -X utf8 scripts/apply_pairing.py                                    # adds the openings of results/pairing_check.json
.venv/Scripts/python -X utf8 scripts/build_results.py --run results/scored/pairs.jsonl   # pairs_*: the outcome figures to quote
```

Rescore the stored answers from scratch (Docker; several hours for all of them; add `--sample 200`
for a spot check) and compare with `results/scored/isolated.jsonl`:

```bash
.venv/Scripts/python -X utf8 scripts/score_answers.py --split heldout --out results/scored/mine.jsonl --models allam-2-7b gpt-oss-120b gpt-oss-20b laguna-xs-2.1 nemotron-3-nano-omni nemotron-3.5-lightning nemotron3-ultra qwen3.8-27b
```

The final scores have the same 4,730 labels as the earlier `frozen.jsonl`; between runs, probe counts varied
for a few policies that use rate limits or only partly allow IPv6 neighbour discovery (research log V18).

Check that every stored repair episode still holds under the current extractor and harness (Docker; about
two hours in four parallel shards, `--shard 0/4` to `3/4`), then write the report:

```bash
.venv/Scripts/python -X utf8 scripts/verify_repair.py --work results/repro_repair
.venv/Scripts/python -X utf8 scripts/verify_repair.py --work results/repro_repair --report results/repro_repair.json
```

Agreement between the failure labeller and a human coder. The first coder's codes are in
`results/taxonomy/human_codes/` (research log V20). The commands for that first sample:

```bash
.venv/Scripts/python -X utf8 scripts/taxonomy_agreement.py --by-coder --run results/scored/frozen.jsonl --manual results/taxonomy/human_codes --key results/taxonomy/human_key/key.json --out results/taxonomy/agreement_human_after_fix.md
.venv/Scripts/python -X utf8 scripts/taxonomy_diff.py      # what the labeller fix changed (research log V22)
```

`agreement_human.md` is the blind score of the labeller before that fix; do not overwrite it.

A second coder (research log D28): send `results/taxonomy/human2/send_to_coder.zip` (rebuilt from the two HTML files
there if missing) and nothing else from this repository, then score the file that comes back:

```bash
.venv/Scripts/python -X utf8 scripts/score_second_coder.py path/to/codes_human2.json
```

Check a returned file before scoring it (tick order, likeness to the first coder's file; research log V24, which is
open):

```bash
.venv/Scripts/python -X utf8 scripts/check_coder_files.py path/to/codes_human2.json --out results/taxonomy/coder_file_checks_NEW.json
```

`scripts/pairing_check.py` (Docker) tries the source and port combinations the sampled probes did not (about 3,100
policies, about half an hour in four parallel shards `--shard 0/4` to `3/4`). Add `--control` with its own `--work`
folder to run the reference policies instead; nothing should get through. `scripts/taxonomy_check.py` measured the two
labeller faults before the fix; its stored report is reproduced from commit 5d90c2e.

```bash
.venv/Scripts/python -X utf8 scripts/pairing_check.py --work results/repro_pairing
.venv/Scripts/python -X utf8 scripts/pairing_check.py --work results/repro_pairing --report results/repro_pairing.json
```

Collecting new answers needs your own free API keys in a git-ignored `.env` (`GROQ_API_KEY`,
`OPENROUTER_API_KEY`, `NVIDIA_API_KEY`): `scripts/run_models.py` (free text),
`scripts/run_structured.py` (structured intent), `scripts/run_repair.py` (repair). Cached answers are
never overwritten, so use a new `--out` folder.

## Which file holds what

| Path | What |
|------|------|
| `bench/intents/`, `configs/core_subset.json` | The 200 intents and the 90-intent core subset (frozen) |
| `results/raw/`, `results/raw_structured/` | Model answers as received |
| `results/scored/pairs.jsonl`, `results/structured_pairs/`, `results/repair_pairs.json` | Final outcomes: held-out probes plus the source-and-port check (research log D26, V21) |
| `results/scored/isolated.jsonl`, `results/scored/probes/` | Scores with the held-out probes alone (failure categories, severity) and all probe sets |
| `results/pairing_check*.json` | Openings found by the source-and-port check, its control on the reference policies, and the repeat run |
| `results/scored/frozen.jsonl` | What the human coding sheet was made from (same labels; some load errors differ) |
| `results/scored/final*.jsonl`, `run1.jsonl` and `results/tables/final*`, `run1*`, `frozen*` | Earlier, superseded runs, kept as a record |
| `results/structured/` | Structured-intent scores |
| `results/repair/`, `repair_v2/`, `repair_v3/`, `repair_v4/` | Repair episodes; an episode in a later folder replaces the older one (`scripts/repair_io.py`) |
| `results/repair_check.json`, `repair_check_final.json` | Re-scoring of every repair step before and after the `repair_v4` re-runs |
| `results/tables/pairs_*` | Final outcome tables |
| `results/tables/isolated_*`, `repair_summary.md`, `structured_summary.md` | Tables from the held-out probes alone; final for severity, and (`isolated_v2_taxonomy_*`) for failure categories |
| `results/checker*` | Checker validation runs |
| `results/taxonomy/` | Failure labels (`isolated_v2_labels.jsonl` is current), hand-coding samples, agreement |
| `src/opendoor/` | Intents, generator, compilers, probes, oracle, extraction, model client, labels, repair, structured intent |
| `scripts/` | Generation, scoring, analysis (each file starts with its usage) |

## Models

All answers: temperature 0, one sample per task, no system prompt. Dates are when answers were
collected (2026).

| Study name | Provider and model ID | max tokens | Free-text answers | Dates |
|---|---|---|---|---|
| allam-2-7b | Groq `allam-2-7b` | 2,048 | 670 | 6–20 Nov |
| gpt-oss-120b | Groq `openai/gpt-oss-120b` | 6,000 | 580 | 6–24 Nov |
| gpt-oss-20b | Groq `openai/gpt-oss-20b` | 6,000 | 580 | 6–26 Nov |
| qwen3.8-27b | Groq `qwen/qwen3.8-27b` | 6,000 | 580 | 6–23 Nov |
| nemotron3-ultra | OpenRouter `nvidia/nemotron-3-ultra-550b-a55b:free` | 6,000 | 146 | 19–21 Nov |
| nemotron3-ultra | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b` | 6,000 | 434 | 21–22 Nov |
| laguna-xs-2.1 | NVIDIA `poolside/laguna-xs-2.1` | 8,000 | 580 | 21 Nov |
| nemotron-3-nano-omni | NVIDIA `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` | 8,000 | 580 | 21 Nov |
| nemotron-3.5-lightning | NVIDIA `nvidia/nemotron-3.5-lightning-30b-a3b` | 8,000 | 580 | 20–21 Nov |

`minimax-m3.1-flash` (171 answers) was abandoned for truncation and is not scored.

## What cannot be reproduced

- **Model answers.** Hosted models change or disappear, temperature 0 is not guaranteed to be
  deterministic, and free-tier limits change. The stored answers are the record.
- **One model from two providers.** nemotron3-ultra answers come from two hosts (table above).
- **Provenance gaps.** Structured-intent raw files store the text and token counts but not the
  provider or time. Repair episodes run before the extraction fix of 27 Nov (commit 531b25a) do not
  store the model's reply of each round.
- **Old repair rounds.** For episodes that did not store replies, the start and the final policy were
  re-scored and hold, but the middle rounds cannot be re-scored (research log V18).
- **Exact probe counts.** A few policies give slightly different counts from run to run (see above).
- **The lab.** Results come from the WSL2 kernel listed above with the nf_tables backend. Legacy
  iptables was not tested.

Windows note: run Python with `-X utf8`; the checker needs Docker Desktop running.
