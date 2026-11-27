# Free text (P0) against structured intent, core intents

Sources: results/scored/isolated.jsonl, results/structured/<model>.jsonl, configs/core_subset.json

| model | free n | free correct strict | free correct requested | free correct ipv4 | free over-permissive | structured n | structured correct | structured over-permissive |
|---|---|---|---|---|---|---|---|---|
| gpt-oss-120b | 180 | 4 (2%) | 19 (11%) | 96 (53%) | 63 (35%) | 90 | 74 (82%) | 9 (10%) |
| gpt-oss-20b | 180 | 9 (5%) | 24 (13%) | 74 (41%) | 26 (14%) | 90 | 62 (69%) | 6 (7%) |
| laguna-xs-2.1 | 180 | 19 (11%) | 24 (13%) | 34 (19%) | 104 (58%) | 90 | 56 (62%) | 26 (29%) |
| nemotron-3-nano-omni | 180 | 0 (0%) | 9 (5%) | 43 (24%) | 42 (23%) | 90 | 59 (66%) | 0 (0%) |
| nemotron-3.5-lightning | 180 | 0 (0%) | 10 (6%) | 15 (8%) | 33 (18%) | 90 | 60 (67%) | 0 (0%) |
| nemotron3-ultra | 180 | 35 (19%) | 35 (19%) | 41 (23%) | 99 (55%) | 90 | 76 (84%) | 5 (6%) |
| qwen3.8-27b | 180 | 0 (0%) | 13 (7%) | 59 (33%) | 94 (52%) | 90 | 72 (80%) | 10 (11%) |
