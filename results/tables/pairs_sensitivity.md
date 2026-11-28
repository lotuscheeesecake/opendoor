# Sensitivity checks

## Over-permission with and without truncated answers

| model | over, all answers | over, truncated removed |
|---|---|---|
| allam-2-7b | 351/670 (52%) | 351/362 (97%) |
| gpt-oss-120b | 201/580 (35%) | 201/579 (35%) |
| gpt-oss-20b | 122/580 (21%) | 122/381 (32%) |
| laguna-xs-2.1 | 379/580 (65%) | 379/580 (65%) |
| nemotron-3-nano-omni | 162/580 (28%) | 162/402 (40%) |
| nemotron-3.5-lightning | 111/580 (19%) | 111/349 (32%) |
| nemotron3-ultra | 344/580 (59%) | 344/480 (72%) |
| qwen3.8-27b | 297/580 (51%) | 297/580 (51%) |

## Over-permission by whether the policy loaded without errors

A rule file that fails to load leaves the lab host unfiltered, so it counts as over-permissive. The error is printed, so such a case is not silent to a person who reads the output.

| model | answers | over, loaded cleanly | over, with load errors | share of over-permissive answers with load errors |
|---|---|---|---|---|
| allam-2-7b | 670 | 156 (23%) | 195 (29%) | 56% |
| gpt-oss-120b | 580 | 55 (9%) | 146 (25%) | 73% |
| gpt-oss-20b | 580 | 34 (6%) | 88 (15%) | 72% |
| laguna-xs-2.1 | 580 | 194 (33%) | 185 (32%) | 49% |
| nemotron-3-nano-omni | 580 | 43 (7%) | 119 (21%) | 73% |
| nemotron-3.5-lightning | 580 | 25 (4%) | 86 (15%) | 77% |
| nemotron3-ultra | 580 | 208 (36%) | 136 (23%) | 40% |
| qwen3.8-27b | 580 | 144 (25%) | 153 (26%) | 52% |

## Severity weighting

Mean exposure per loaded, non-truncated answer, and the model's rank (1 = most exposed) under three weightings.

| model | default weights | every passed probe = 1 | any probe with weight >= 2.5 |
|---|---|---|---|
| allam-2-7b | 234.50 (rank 1) | 159.72 (rank 1) | 0.97 (rank 1) |
| gpt-oss-120b | 131.44 (rank 3) | 81.22 (rank 4) | 0.27 (rank 7) |
| gpt-oss-20b | 98.66 (rank 7) | 70.48 (rank 7) | 0.24 (rank 8) |
| laguna-xs-2.1 | 190.25 (rank 2) | 119.82 (rank 2) | 0.56 (rank 2) |
| nemotron-3-nano-omni | 127.21 (rank 4) | 89.18 (rank 3) | 0.39 (rank 4) |
| nemotron-3.5-lightning | 98.25 (rank 8) | 67.95 (rank 8) | 0.32 (rank 6) |
| nemotron3-ultra | 121.13 (rank 6) | 76.31 (rank 5) | 0.34 (rank 5) |
| qwen3.8-27b | 123.68 (rank 5) | 74.76 (rank 6) | 0.41 (rank 3) |

The three definitions of "works" are in the <run>_{strict,requested,ipv4}_*.md tables, and the no-truncation outcome tables in <run>_strict_notrunc_*.md.
