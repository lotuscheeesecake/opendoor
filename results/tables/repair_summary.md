# Repair summary (held-out probes)

Source: results/repair/<arm>/<model>/<lang>/*.json

| arm | model | lang | episodes | started correct | ended correct | improved | worse | rounds (mean) |
|---|---|---|---|---|---|---|---|---|
| cex | laguna-xs-2.1 | iptables | 199 | 0 | 32 | 45 | 79 | 2.5 |
| cex | laguna-xs-2.1 | nftables | 158 | 0 | 1 | 10 | 9 | 2.7 |
| cex | nemotron-3.5-lightning | iptables | 131 | 0 | 0 | 4 | 3 | 1.4 |
| cex | nemotron-3.5-lightning | nftables | 118 | 0 | 0 | 12 | 1 | 1.3 |
| cex | qwen3.8-27b | iptables | 7 | 0 | 0 | 5 | 1 | 2.9 |
| control | laguna-xs-2.1 | iptables | 199 | 0 | 20 | 33 | 60 | 2.8 |
| control | laguna-xs-2.1 | nftables | 158 | 0 | 0 | 15 | 16 | 2.9 |
| control | nemotron-3.5-lightning | iptables | 131 | 0 | 1 | 4 | 1 | 1.7 |
| control | nemotron-3.5-lightning | nftables | 118 | 0 | 0 | 13 | 2 | 1.5 |
