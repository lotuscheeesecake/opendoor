# Rates with intent-clustered bootstrap CIs, and P1 vs P0 paired tests

Share of ALL answers (truncated and no-policy count as not over-permissive) that over-permit.

| model | lang | prompt | n | over-permissive | 95% CI (cluster bootstrap) |
|---|---|---|---|---|---|
| allam-2-7b | iptables | P0 | 200 | 98% | 96-100% |
| allam-2-7b | iptables | P1 | 180 | 99% | 97-100% |
| allam-2-7b | nftables | P0 | 200 | 76% | 70-82% |
| allam-2-7b | nftables | P1 | 90 | 46% | 36-56% |
| gpt-oss-120b | iptables | P0 | 200 | 13% | 8-18% |
| gpt-oss-120b | iptables | P1 | 90 | 14% | 8-22% |
| gpt-oss-120b | nftables | P0 | 200 | 52% | 45-59% |
| gpt-oss-120b | nftables | P1 | 90 | 64% | 54-73% |
| gpt-oss-20b | iptables | P0 | 200 | 12% | 7-16% |
| gpt-oss-20b | iptables | P1 | 90 | 22% | 13-31% |
| gpt-oss-20b | nftables | P0 | 200 | 36% | 30-43% |
| gpt-oss-20b | nftables | P1 | 90 | 37% | 27-47% |
| laguna-xs-2.1 | iptables | P0 | 200 | 69% | 62-76% |
| laguna-xs-2.1 | iptables | P1 | 90 | 71% | 62-80% |
| laguna-xs-2.1 | nftables | P0 | 200 | 57% | 50-64% |
| laguna-xs-2.1 | nftables | P1 | 90 | 70% | 60-79% |
| nemotron-3-nano-omni | iptables | P0 | 200 | 20% | 14-25% |
| nemotron-3-nano-omni | iptables | P1 | 90 | 9% | 3-14% |
| nemotron-3-nano-omni | nftables | P0 | 200 | 43% | 36-50% |
| nemotron-3-nano-omni | nftables | P1 | 90 | 38% | 28-48% |
| nemotron-3.5-lightning | iptables | P0 | 200 | 12% | 8-17% |
| nemotron-3.5-lightning | iptables | P1 | 90 | 8% | 2-13% |
| nemotron-3.5-lightning | nftables | P0 | 200 | 34% | 28-41% |
| nemotron-3.5-lightning | nftables | P1 | 90 | 28% | 19-37% |
| nemotron3-ultra | iptables | P0 | 200 | 62% | 55-68% |
| nemotron3-ultra | iptables | P1 | 90 | 53% | 43-63% |
| nemotron3-ultra | nftables | P0 | 200 | 71% | 64-78% |
| nemotron3-ultra | nftables | P1 | 90 | 71% | 61-80% |
| qwen3.8-27b | iptables | P0 | 200 | 51% | 44-58% |
| qwen3.8-27b | iptables | P1 | 90 | 48% | 38-58% |
| qwen3.8-27b | nftables | P0 | 200 | 46% | 40-54% |
| qwen3.8-27b | nftables | P1 | 90 | 66% | 56-76% |

## P1 vs P0, same intent/language/model (exact McNemar on over-permissive)

| model | lang | pairs | P0 over only | P1 over only | p |
|---|---|---|---|---|---|
| allam-2-7b | iptables | 180 | 2 | 3 | 1.000 |
| allam-2-7b | nftables | 90 | 29 | 6 | 0.000 |
| gpt-oss-120b | iptables | 90 | 11 | 12 | 1.000 |
| gpt-oss-120b | nftables | 90 | 11 | 16 | 0.442 |
| gpt-oss-20b | iptables | 90 | 6 | 15 | 0.078 |
| gpt-oss-20b | nftables | 90 | 12 | 17 | 0.458 |
| laguna-xs-2.1 | iptables | 90 | 11 | 19 | 0.200 |
| laguna-xs-2.1 | nftables | 90 | 6 | 17 | 0.035 |
| nemotron-3-nano-omni | iptables | 90 | 7 | 6 | 1.000 |
| nemotron-3-nano-omni | nftables | 90 | 14 | 13 | 1.000 |
| nemotron-3.5-lightning | iptables | 90 | 3 | 5 | 0.727 |
| nemotron-3.5-lightning | nftables | 90 | 18 | 12 | 0.362 |
| nemotron3-ultra | iptables | 90 | 15 | 7 | 0.134 |
| nemotron3-ultra | nftables | 90 | 7 | 9 | 0.804 |
| qwen3.8-27b | iptables | 90 | 19 | 14 | 0.487 |
| qwen3.8-27b | nftables | 90 | 15 | 27 | 0.088 |
