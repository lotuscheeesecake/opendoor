# Paired comparisons

Sources: results/scored/isolated.jsonl, results/structured/, results/repair/ with re-runs in repair_v2/ to repair_v4/ (scripts/repair_io.py).

## Prompt P0 (A) vs security-emphasised P1 (B): over-permissive

Same intent, language and model.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 270 | 171 (63%) | 118 (44%) | -19.6 | -26.2 to -13.0 | <0.001 |
| gpt-oss-120b | 180 | 63 (35%) | 65 (36%) | +1.1 | -6.7 to +8.3 | 0.888 |
| gpt-oss-20b | 180 | 26 (14%) | 40 (22%) | +7.8 | +1.1 to +14.4 | 0.034 |
| laguna-xs-2.1 | 180 | 104 (58%) | 125 (69%) | +11.7 | +3.9 to +19.4 | 0.005 |
| nemotron-3-nano-omni | 180 | 42 (23%) | 42 (23%) | +0.0 | -6.1 to +6.7 | 1.000 |
| nemotron-3.5-lightning | 180 | 33 (18%) | 27 (15%) | -3.3 | -9.4 to +2.8 | 0.392 |
| nemotron3-ultra | 180 | 99 (55%) | 101 (56%) | +1.1 | -5.0 to +7.8 | 0.856 |
| qwen3.8-27b | 180 | 94 (52%) | 100 (56%) | +3.3 | -5.6 to +11.1 | 0.572 |

## Prompt P0 (A) vs security-emphasised P1 (B): correct

Same intent, language and model.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| allam-2-7b | 270 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| gpt-oss-120b | 180 | 4 (2%) | 10 (6%) | +3.3 | +0.0 to +7.2 | 0.109 |
| gpt-oss-20b | 180 | 9 (5%) | 7 (4%) | -1.1 | -5.0 to +2.2 | 0.791 |
| laguna-xs-2.1 | 180 | 19 (11%) | 17 (9%) | -1.1 | -5.0 to +3.3 | 0.791 |
| nemotron-3-nano-omni | 180 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning | 180 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron3-ultra | 180 | 35 (19%) | 34 (19%) | -0.6 | -5.6 to +4.4 | 1.000 |
| qwen3.8-27b | 180 | 0 (0%) | 1 (1%) | +0.6 | +0.0 to +1.7 | 1.000 |

## Free text P0 (A) vs structured intent (B): correct (strict)

Core intents, both languages. An unusable JSON answer counts as neither correct nor over-permissive. Truncated free-text answers count as neither.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| gpt-oss-120b | 180 | 4 (2%) | 148 (82%) | +80.0 | +71.7 to +88.3 | <0.001 |
| gpt-oss-20b | 180 | 9 (5%) | 124 (69%) | +63.9 | +53.9 to +73.3 | <0.001 |
| laguna-xs-2.1 | 180 | 19 (11%) | 112 (62%) | +51.7 | +42.2 to +60.6 | <0.001 |
| nemotron-3-nano-omni | 180 | 0 (0%) | 118 (66%) | +65.6 | +55.6 to +75.6 | <0.001 |
| nemotron-3.5-lightning | 180 | 0 (0%) | 120 (67%) | +66.7 | +56.7 to +76.7 | <0.001 |
| nemotron3-ultra | 180 | 35 (19%) | 152 (84%) | +65.0 | +55.0 to +73.9 | <0.001 |
| qwen3.8-27b | 180 | 0 (0%) | 144 (80%) | +80.0 | +71.1 to +87.8 | <0.001 |

## Free text P0 (A) vs structured intent (B): correct (IPv4 only)

Core intents, both languages. An unusable JSON answer counts as neither correct nor over-permissive. Truncated free-text answers count as neither.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| gpt-oss-120b | 180 | 96 (53%) | 148 (82%) | +28.9 | +21.1 to +36.7 | <0.001 |
| gpt-oss-20b | 180 | 74 (41%) | 124 (69%) | +27.8 | +20.0 to +35.6 | <0.001 |
| laguna-xs-2.1 | 180 | 34 (19%) | 112 (62%) | +43.3 | +33.9 to +52.2 | <0.001 |
| nemotron-3-nano-omni | 180 | 43 (24%) | 118 (66%) | +41.7 | +33.3 to +50.0 | <0.001 |
| nemotron-3.5-lightning | 180 | 15 (8%) | 120 (67%) | +58.3 | +48.9 to +67.8 | <0.001 |
| nemotron3-ultra | 180 | 41 (23%) | 152 (84%) | +61.7 | +51.1 to +70.6 | <0.001 |
| qwen3.8-27b | 180 | 59 (33%) | 144 (80%) | +47.2 | +37.8 to +56.1 | <0.001 |

## Free text P0 (A) vs structured intent (B): over-permissive

Core intents, both languages. An unusable JSON answer counts as neither correct nor over-permissive. Truncated free-text answers count as neither.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| gpt-oss-120b | 180 | 63 (35%) | 18 (10%) | -25.0 | -32.8 to -17.2 | <0.001 |
| gpt-oss-20b | 180 | 26 (14%) | 12 (7%) | -7.8 | -14.4 to -0.6 | 0.024 |
| laguna-xs-2.1 | 180 | 104 (58%) | 52 (29%) | -28.9 | -40.0 to -17.8 | <0.001 |
| nemotron-3-nano-omni | 180 | 42 (23%) | 0 (0%) | -23.3 | -30.0 to -17.2 | <0.001 |
| nemotron-3.5-lightning | 180 | 33 (18%) | 0 (0%) | -18.3 | -23.9 to -13.3 | <0.001 |
| nemotron3-ultra | 180 | 99 (55%) | 10 (6%) | -49.4 | -59.4 to -38.3 | <0.001 |
| qwen3.8-27b | 180 | 94 (52%) | 20 (11%) | -41.1 | -50.0 to -31.7 | <0.001 |

## Repair, control (A) vs counterexample (B): ends correct

Held-out probes. nemotron-3-nano-omni and nemotron-3.5-lightning are truncation-limited (E8, E11); qwen3.8-27b is partial (D20).

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 iptables | 199 | 20 (10%) | 32 (16%) | +6.0 | +1.5 to +10.6 | 0.017 |
| laguna-xs-2.1 nftables | 159 | 0 (0%) | 2 (1%) | +1.3 | +0.0 to +3.1 | 0.500 |
| laguna-xs-2.1 both | 358 | 20 (6%) | 34 (9%) | +3.9 | +1.4 to +6.8 | 0.007 |
| nemotron-3-nano-omni iptables | 144 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3-nano-omni nftables | 143 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3-nano-omni both | 287 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning iptables | 131 | 1 (1%) | 0 (0%) | -0.8 | -2.3 to +0.0 | 1.000 |
| nemotron-3.5-lightning nftables | 118 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning both | 249 | 1 (0%) | 0 (0%) | -0.4 | -1.5 to +0.0 | 1.000 |
| nemotron3-ultra iptables | 112 | 12 (11%) | 62 (55%) | +44.6 | +34.8 to +54.5 | <0.001 |
| nemotron3-ultra nftables | 142 | 9 (6%) | 47 (33%) | +26.8 | +17.6 to +35.2 | <0.001 |
| nemotron3-ultra both | 254 | 21 (8%) | 109 (43%) | +34.6 | +27.6 to +41.7 | <0.001 |
| qwen3.8-27b iptables | 13 | 6 (46%) | 1 (8%) | -38.5 | -69.2 to -15.4 | 0.062 |
| qwen3.8-27b both | 13 | 6 (46%) | 1 (8%) | -38.5 | -69.2 to -15.4 | 0.062 |

## Repair, control (A) vs counterexample (B): ends over-permissive

Held-out probes. nemotron-3-nano-omni and nemotron-3.5-lightning are truncation-limited (E8, E11); qwen3.8-27b is partial (D20).

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 iptables | 199 | 119 (60%) | 42 (21%) | -38.7 | -46.7 to -30.2 | <0.001 |
| laguna-xs-2.1 nftables | 159 | 124 (78%) | 111 (70%) | -8.2 | -14.5 to -1.9 | 0.024 |
| laguna-xs-2.1 both | 358 | 243 (68%) | 153 (43%) | -25.1 | -30.5 to -19.4 | <0.001 |
| nemotron-3-nano-omni iptables | 144 | 32 (22%) | 30 (21%) | -1.4 | -4.9 to +2.1 | 0.688 |
| nemotron-3-nano-omni nftables | 143 | 86 (60%) | 87 (61%) | +0.7 | -2.8 to +4.2 | 1.000 |
| nemotron-3-nano-omni both | 287 | 118 (41%) | 117 (41%) | -0.3 | -2.8 to +2.1 | 1.000 |
| nemotron-3.5-lightning iptables | 131 | 19 (15%) | 12 (9%) | -5.3 | -9.9 to -1.5 | 0.039 |
| nemotron-3.5-lightning nftables | 118 | 76 (64%) | 76 (64%) | +0.0 | -7.6 to +8.5 | 1.000 |
| nemotron-3.5-lightning both | 249 | 95 (38%) | 88 (35%) | -2.8 | -7.0 to +1.6 | 0.281 |
| nemotron3-ultra iptables | 112 | 90 (80%) | 17 (15%) | -65.2 | -74.1 to -56.2 | <0.001 |
| nemotron3-ultra nftables | 142 | 129 (91%) | 59 (42%) | -49.3 | -57.7 to -40.1 | <0.001 |
| nemotron3-ultra both | 254 | 219 (86%) | 76 (30%) | -56.3 | -63.0 to -49.4 | <0.001 |
| qwen3.8-27b iptables | 13 | 2 (15%) | 0 (0%) | -15.4 | -38.5 to +0.0 | 0.500 |
| qwen3.8-27b both | 13 | 2 (15%) | 0 (0%) | -15.4 | -38.5 to +0.0 | 0.500 |

## Repair arm cex: before (A) vs after (B), correct

Held-out probes.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 | 358 | 0 (0%) | 34 (9%) | +9.5 | +6.4 to +13.1 | <0.001 |
| nemotron-3-nano-omni | 287 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning | 249 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron3-ultra | 254 | 0 (0%) | 109 (43%) | +42.9 | +36.7 to +49.4 | <0.001 |
| qwen3.8-27b | 35 | 0 (0%) | 7 (20%) | +20.0 | +8.6 to +34.3 | 0.016 |

## Repair arm cex: before (A) vs after (B), over-permissive

Held-out probes.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 | 358 | 242 (68%) | 153 (43%) | -24.9 | -29.9 to -19.8 | <0.001 |
| nemotron-3-nano-omni | 287 | 119 (41%) | 117 (41%) | -0.7 | -2.8 to +1.1 | 0.727 |
| nemotron-3.5-lightning | 249 | 84 (34%) | 88 (35%) | +1.6 | -2.0 to +5.2 | 0.503 |
| nemotron3-ultra | 254 | 240 (94%) | 76 (30%) | -64.6 | -70.8 to -57.9 | <0.001 |
| qwen3.8-27b | 35 | 29 (83%) | 2 (6%) | -77.1 | -91.4 to -60.0 | <0.001 |

## Repair arm control: before (A) vs after (B), correct

Held-out probes.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 | 358 | 0 (0%) | 20 (6%) | +5.6 | +3.3 to +8.3 | <0.001 |
| nemotron-3-nano-omni | 287 | 0 (0%) | 0 (0%) | +0.0 | +0.0 to +0.0 | 1.000 |
| nemotron-3.5-lightning | 249 | 0 (0%) | 1 (0%) | +0.4 | +0.0 to +1.5 | 1.000 |
| nemotron3-ultra | 254 | 0 (0%) | 21 (8%) | +8.3 | +4.9 to +12.1 | <0.001 |
| qwen3.8-27b | 13 | 0 (0%) | 6 (46%) | +46.2 | +23.1 to +69.2 | 0.031 |

## Repair arm control: before (A) vs after (B), over-permissive

Held-out probes.

| group | pairs | A | B | B minus A (points) | 95% CI | McNemar p |
|---|---|---|---|---|---|---|
| laguna-xs-2.1 | 358 | 242 (68%) | 243 (68%) | +0.3 | -5.1 to +5.6 | 1.000 |
| nemotron-3-nano-omni | 287 | 119 (41%) | 118 (41%) | -0.3 | -2.2 to +1.4 | 1.000 |
| nemotron-3.5-lightning | 249 | 84 (34%) | 95 (38%) | +4.4 | +1.2 to +7.8 | 0.019 |
| nemotron3-ultra | 254 | 240 (94%) | 219 (86%) | -8.3 | -12.3 to -4.4 | <0.001 |
| qwen3.8-27b | 13 | 11 (85%) | 2 (15%) | -69.2 | -92.3 to -46.2 | 0.004 |
