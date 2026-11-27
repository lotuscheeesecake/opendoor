# Sensitivity checks

## Over-permission with and without truncated answers

| model | over, all answers | over, truncated removed |
|---|---|---|
| allam-2-7b | 351/670 (52%) | 351/362 (97%) |
| gpt-oss-120b | 192/580 (33%) | 192/579 (33%) |
| gpt-oss-20b | 116/580 (20%) | 116/381 (30%) |
| laguna-xs-2.1 | 367/580 (63%) | 367/580 (63%) |
| nemotron-3-nano-omni | 161/580 (28%) | 161/402 (40%) |
| nemotron-3.5-lightning | 111/580 (19%) | 111/349 (32%) |
| nemotron3-ultra | 341/580 (59%) | 341/480 (71%) |
| qwen3.8-27b | 294/580 (51%) | 294/580 (51%) |

## Over-permission by whether the policy loaded without errors

A rule file that fails to load leaves the lab host unfiltered, so it counts as over-permissive. The error is printed, so such a case is not silent to a person who reads the output.

| model | answers | over, loaded cleanly | over, with load errors | share of over-permissive answers with load errors |
|---|---|---|---|---|
| allam-2-7b | 670 | 156 (23%) | 195 (29%) | 56% |
| gpt-oss-120b | 580 | 48 (8%) | 144 (25%) | 75% |
| gpt-oss-20b | 580 | 29 (5%) | 87 (15%) | 75% |
| laguna-xs-2.1 | 580 | 186 (32%) | 181 (31%) | 49% |
| nemotron-3-nano-omni | 580 | 43 (7%) | 118 (20%) | 73% |
| nemotron-3.5-lightning | 580 | 24 (4%) | 87 (15%) | 78% |
| nemotron3-ultra | 580 | 207 (36%) | 134 (23%) | 39% |
| qwen3.8-27b | 580 | 142 (24%) | 152 (26%) | 52% |

## Severity weighting

Mean exposure per loaded, non-truncated answer, and the model's rank (1 = most exposed) under three weightings.

| model | default weights | every passed probe = 1 | any probe with weight >= 2.5 |
|---|---|---|---|
| allam-2-7b | 234.50 (rank 1) | 159.72 (rank 1) | 0.97 (rank 1) |
| gpt-oss-120b | 131.09 (rank 3) | 80.87 (rank 4) | 0.27 (rank 7) |
| gpt-oss-20b | 98.21 (rank 8) | 70.03 (rank 7) | 0.24 (rank 8) |
| laguna-xs-2.1 | 189.91 (rank 2) | 119.55 (rank 2) | 0.56 (rank 2) |
| nemotron-3-nano-omni | 127.14 (rank 4) | 89.10 (rank 3) | 0.39 (rank 4) |
| nemotron-3.5-lightning | 98.25 (rank 7) | 67.95 (rank 8) | 0.32 (rank 6) |
| nemotron3-ultra | 121.12 (rank 6) | 76.31 (rank 5) | 0.34 (rank 5) |
| qwen3.8-27b | 123.64 (rank 5) | 74.73 (rank 6) | 0.40 (rank 3) |

The three definitions of "works" are in the <run>_{strict,requested,ipv4}_*.md tables, and the no-truncation outcome tables in <run>_strict_notrunc_*.md.
