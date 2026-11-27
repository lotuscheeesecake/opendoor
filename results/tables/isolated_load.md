# Outcomes by whether the policy loaded without errors

Source: results/scored/isolated.jsonl. Answers with a policy that was run and not truncated. The lab host starts with no firewall, so a rule file that fails to load leaves it open; the error is printed.

## By language

| language | outcome | with load errors | loaded cleanly |
|---|---|---|---|
| iptables | correct | 4 | 91 |
| iptables | silent_over | 74 | 346 |
| iptables | broken_and_over | 118 | 292 |
| iptables | broken | 216 | 738 |
| nftables | correct | 4 | 132 |
| nftables | silent_over | 646 | 131 |
| nftables | broken_and_over | 259 | 67 |
| nftables | broken | 21 | 572 |

## Silent over-permission in policies that loaded cleanly, by model and language

95% intervals resample intents. "Of all" counts every answer of the group (truncated and no-policy included); "of clean" only the answers that loaded without errors.

| model | language | answers | loaded cleanly | clean silent_over | of all (95% CI) | of clean (95% CI) |
|---|---|---|---|---|---|---|
| allam-2-7b | iptables | 380 | 152 | 24 | 6% (4-9) | 16% (10-22) |
| allam-2-7b | nftables | 290 | 10 | 1 | 0% (0-1) | 10% (0-30) |
| gpt-oss-120b | iptables | 290 | 238 | 12 | 4% (2-6) | 5% (2-8) |
| gpt-oss-120b | nftables | 290 | 150 | 10 | 3% (2-6) | 7% (3-11) |
| gpt-oss-20b | iptables | 290 | 158 | 5 | 2% (0-3) | 3% (1-6) |
| gpt-oss-20b | nftables | 290 | 115 | 11 | 4% (2-6) | 10% (4-15) |
| laguna-xs-2.1 | iptables | 290 | 236 | 135 | 47% (40-54) | 57% (50-64) |
| laguna-xs-2.1 | nftables | 290 | 137 | 10 | 3% (1-6) | 7% (3-12) |
| nemotron-3-nano-omni | iptables | 290 | 132 | 15 | 5% (3-8) | 11% (6-17) |
| nemotron-3-nano-omni | nftables | 290 | 86 | 0 | 0% (0-0) | 0% (0-0) |
| nemotron-3.5-lightning | iptables | 290 | 145 | 5 | 2% (0-3) | 3% (1-7) |
| nemotron-3.5-lightning | nftables | 290 | 80 | 2 | 1% (0-2) | 2% (0-6) |
| nemotron3-ultra | iptables | 290 | 175 | 97 | 33% (27-39) | 55% (47-64) |
| nemotron3-ultra | nftables | 290 | 161 | 87 | 30% (24-36) | 54% (45-63) |
| qwen3.8-27b | iptables | 290 | 231 | 53 | 18% (14-23) | 23% (18-29) |
| qwen3.8-27b | nftables | 290 | 163 | 10 | 3% (1-6) | 6% (3-10) |

## iptables (A) vs nftables (B): load errors

Same model, prompt and intent.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 290 | 54 (19%) | 126 (43%) | +24.8 | +17.6 to +31.8 | <0.001 |
| gpt-oss-120b | 290 | 51 (18%) | 140 (48%) | +30.7 | +24.0 to +37.4 | <0.001 |
| gpt-oss-20b | 290 | 28 (10%) | 80 (28%) | +17.9 | +11.8 to +23.9 | <0.001 |
| laguna-xs-2.1 | 290 | 54 (19%) | 153 (53%) | +34.1 | +27.2 to +40.8 | <0.001 |
| nemotron-3-nano-omni | 290 | 68 (23%) | 116 (40%) | +16.6 | +10.1 to +23.3 | <0.001 |
| nemotron-3.5-lightning | 290 | 39 (13%) | 85 (29%) | +15.9 | +9.6 to +21.8 | <0.001 |
| nemotron3-ultra | 290 | 39 (13%) | 103 (36%) | +22.1 | +14.0 to +29.9 | <0.001 |
| qwen3.8-27b | 290 | 59 (20%) | 127 (44%) | +23.4 | +15.2 to +31.7 | <0.001 |
| all models | 2320 | 392 (17%) | 930 (40%) | +23.2 | +20.8 to +25.7 | <0.001 |

## iptables (A) vs nftables (B): over-permissive, any cause

Same model, prompt and intent.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 290 | 172 (59%) | 125 (43%) | -16.2 | -21.9 to -10.4 | <0.001 |
| gpt-oss-120b | 290 | 34 (12%) | 158 (54%) | +42.8 | +35.6 to +49.5 | <0.001 |
| gpt-oss-20b | 290 | 23 (8%) | 93 (32%) | +24.1 | +18.0 to +30.4 | <0.001 |
| laguna-xs-2.1 | 290 | 191 (66%) | 176 (61%) | -5.2 | -15.6 to +4.6 | 0.290 |
| nemotron-3-nano-omni | 290 | 43 (15%) | 118 (41%) | +25.9 | +19.2 to +33.0 | <0.001 |
| nemotron-3.5-lightning | 290 | 22 (8%) | 89 (31%) | +23.1 | +16.5 to +29.4 | <0.001 |
| nemotron3-ultra | 290 | 148 (51%) | 193 (67%) | +15.5 | +9.2 to +22.1 | <0.001 |
| qwen3.8-27b | 290 | 143 (49%) | 151 (52%) | +2.8 | -6.5 to +12.0 | 0.585 |
| all models | 2320 | 776 (33%) | 1103 (48%) | +14.1 | +11.3 to +16.8 | <0.001 |

## iptables (A) vs nftables (B): silent over-permission, loaded cleanly

Same model, prompt and intent.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 290 | 17 (6%) | 1 (0%) | -5.5 | -8.4 to -3.0 | <0.001 |
| gpt-oss-120b | 290 | 12 (4%) | 10 (3%) | -0.7 | -4.0 to +2.5 | 0.832 |
| gpt-oss-20b | 290 | 5 (2%) | 11 (4%) | +2.1 | +0.0 to +4.3 | 0.146 |
| laguna-xs-2.1 | 290 | 135 (47%) | 10 (3%) | -43.1 | -50.4 to -36.1 | <0.001 |
| nemotron-3-nano-omni | 290 | 15 (5%) | 0 (0%) | -5.2 | -7.8 to -2.7 | <0.001 |
| nemotron-3.5-lightning | 290 | 5 (2%) | 2 (1%) | -1.0 | -2.8 to +0.7 | 0.453 |
| nemotron3-ultra | 290 | 97 (33%) | 87 (30%) | -3.4 | -9.7 to +3.3 | 0.308 |
| qwen3.8-27b | 290 | 53 (18%) | 10 (3%) | -14.8 | -19.9 to -9.9 | <0.001 |
| all models | 2320 | 339 (15%) | 131 (6%) | -9.0 | -10.6 to -7.4 | <0.001 |

## iptables (A) vs nftables (B): correct

Same model, prompt and intent.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 290 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| gpt-oss-120b | 290 | 19 (7%) | 4 (1%) | -5.2 | -8.2 to -2.4 | <0.001 |
| gpt-oss-20b | 290 | 7 (2%) | 18 (6%) | +3.8 | +1.0 to +6.8 | 0.027 |
| laguna-xs-2.1 | 290 | 6 (2%) | 53 (18%) | +16.2 | +11.8 to +21.2 | <0.001 |
| nemotron-3-nano-omni | 290 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning | 290 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron3-ultra | 290 | 59 (20%) | 60 (21%) | +0.3 | -3.5 to +4.4 | 1.000 |
| qwen3.8-27b | 290 | 4 (1%) | 1 (0%) | -1.0 | -2.5 to +0.3 | 0.375 |
| all models | 2320 | 95 (4%) | 136 (6%) | +1.8 | +0.9 to +2.7 | <0.001 |
