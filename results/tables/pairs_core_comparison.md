# Free text (P0) against structured intent, core intents

Sources: results/scored/pairs.jsonl, results/structured_pairs/<model>.jsonl, configs/core_subset.json

| model | free n | free correct strict | free correct requested | free correct ipv4 | free over-permissive | structured n | structured correct | structured over-permissive |
|---|---|---|---|---|---|---|---|---|
| gpt-oss-120b | 180 | 4 (2%) | 19 (11%) | 96 (53%) | 65 (36%) | 90 | 60 (67%) | 29 (32%) |
| gpt-oss-20b | 180 | 9 (5%) | 24 (13%) | 74 (41%) | 30 (17%) | 90 | 59 (66%) | 11 (12%) |
| laguna-xs-2.1 | 180 | 19 (11%) | 24 (13%) | 34 (19%) | 108 (60%) | 90 | 56 (62%) | 27 (30%) |
| nemotron-3-nano-omni | 180 | 0 (0%) | 9 (5%) | 43 (24%) | 42 (23%) | 90 | 59 (66%) | 0 (0%) |
| nemotron-3.5-lightning | 180 | 0 (0%) | 10 (6%) | 15 (8%) | 33 (18%) | 90 | 60 (67%) | 0 (0%) |
| nemotron3-ultra | 180 | 33 (18%) | 33 (18%) | 39 (22%) | 101 (56%) | 90 | 69 (77%) | 12 (13%) |
| qwen3.8-27b | 180 | 0 (0%) | 13 (7%) | 58 (32%) | 95 (53%) | 90 | 60 (67%) | 29 (32%) |
