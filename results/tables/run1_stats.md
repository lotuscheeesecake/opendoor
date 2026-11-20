# Rates with intent-clustered bootstrap CIs, and P1 vs P0 paired tests

Share of ALL answers (truncated and no-policy count as not over-permissive) that over-permit.

| model | lang | prompt | n | over-permissive | 95% CI (cluster bootstrap) |
|---|---|---|---|---|---|
| allam-2-7b | iptables | P0 | 200 | 98% | 96-100% |
| allam-2-7b | iptables | P1 | 150 | 99% | 98-100% |
| allam-2-7b | nftables | P0 | 182 | 78% | 71-84% |
| gpt-oss-120b | iptables | P0 | 143 | 9% | 4-14% |
| gpt-oss-20b | iptables | P0 | 107 | 4% | 1-7% |
| qwen3.8-27b | iptables | P0 | 194 | 51% | 44-58% |

## P1 vs P0, same intent/language/model (exact McNemar on over-permissive)

| model | lang | pairs | P0 over only | P1 over only | p |
|---|---|---|---|---|---|
| allam-2-7b | iptables | 150 | 1 | 0 | 1.000 |
