# Repair summary (held-out probes)

Source: results/repair/<arm>/<model>/<lang>/*.json, replaced by repair_v2/, repair_v3/ and repair_v4/ where re-run (log V15, V17, V18); labels changed by results/repair_pairs.json

| arm | model | lang | episodes | started correct | ended correct | improved | worse | rounds (mean) |
|---|---|---|---|---|---|---|---|---|
| cex | laguna-xs-2.1 | iptables | 199 | 0 | 32 | 46 | 77 | 2.5 |
| cex | laguna-xs-2.1 | nftables | 159 | 0 | 2 | 11 | 9 | 2.9 |
| cex | nemotron-3-nano-omni | iptables | 144 | 0 | 0 | 1 | 5 | 1.3 |
| cex | nemotron-3-nano-omni | nftables | 143 | 0 | 0 | 3 | 0 | 1.2 |
| cex | nemotron-3.5-lightning | iptables | 131 | 0 | 0 | 4 | 3 | 1.4 |
| cex | nemotron-3.5-lightning | nftables | 118 | 0 | 0 | 12 | 1 | 1.3 |
| cex | nemotron3-ultra | iptables | 112 | 0 | 62 | 63 | 27 | 1.6 |
| cex | nemotron3-ultra | nftables | 142 | 0 | 46 | 50 | 28 | 1.7 |
| cex | qwen3.8-27b | iptables | 35 | 0 | 7 | 24 | 6 | 2.8 |
| control | laguna-xs-2.1 | iptables | 199 | 0 | 20 | 34 | 58 | 2.8 |
| control | laguna-xs-2.1 | nftables | 159 | 0 | 0 | 25 | 17 | 2.9 |
| control | nemotron-3-nano-omni | iptables | 144 | 0 | 0 | 1 | 2 | 1.1 |
| control | nemotron-3-nano-omni | nftables | 143 | 0 | 0 | 4 | 0 | 1.1 |
| control | nemotron-3.5-lightning | iptables | 131 | 0 | 1 | 4 | 1 | 1.7 |
| control | nemotron-3.5-lightning | nftables | 118 | 0 | 0 | 13 | 2 | 1.5 |
| control | nemotron3-ultra | iptables | 112 | 0 | 12 | 13 | 26 | 2.0 |
| control | nemotron3-ultra | nftables | 142 | 0 | 9 | 17 | 14 | 2.4 |
| control | qwen3.8-27b | iptables | 13 | 0 | 6 | 11 | 0 | 2.5 |
