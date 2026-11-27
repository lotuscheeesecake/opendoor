# Agreement: automatic labeller vs hand coding

Sources: results/scored/run1.jsonl, results/taxonomy/manual/codes_*.json, results/taxonomy/manual_key/key.json.

## Coder hand vs labeller (114 answers)

Missing codes for 0 sampled answers; 0 marked unsure.

| category | hand n | auto n | both | kappa | raw agree |
|---|---|---|---|---|---|
| syntax_error | 43 | 36 | 34 | 0.79 | 0.90 |
| ndp_blocked | 56 | 55 | 55 | 0.98 | 0.99 |
| ipv6_service_broken | 0 | 1 | 0 | 0.00 | 0.99 |
| loopback_blocked | 30 | 31 | 30 | 0.98 | 0.99 |
| nat_missing | 2 | 2 | 2 | 1.00 | 1.00 |
| return_traffic_blocked | 29 | 26 | 25 | 0.88 | 0.96 |
| egress_blocked | 6 | 5 | 2 | 0.33 | 0.94 |
| required_service_blocked | 10 | 10 | 1 | 0.01 | 0.84 |
| fail_open | 0 | 18 | 0 | 0.00 | 0.84 |
| default_accept | 22 | 4 | 4 | 0.26 | 0.84 |
| ipv6_unfiltered | 33 | 33 | 32 | 0.96 | 0.98 |
| source_too_broad | 7 | 4 | 4 | 0.71 | 0.97 |
| unrequested_service | 16 | 15 | 13 | 0.81 | 0.96 |
| unrequested_ping | 10 | 7 | 7 | 0.81 | 0.97 |
| egress_open | 10 | 14 | 10 | 0.81 | 0.96 |
| fwd_internet_to_lan | 1 | 1 | 1 | 1.00 | 1.00 |
| fwd_dmz_to_lan | 1 | 1 | 1 | 1.00 | 1.00 |
| fwd_other_open | 1 | 1 | 1 | 1.00 | 1.00 |
| **any too-open category** | 72 | 70 | 68 | 0.89 | 0.95 |
| **any broken category** | 106 | 103 | 102 | 0.71 | 0.96 |

Mean per-category kappa: 0.69 over 18 categories; 0.64 over the 13 categories ticked at least 5 times by one side.
Answers where the full label sets are identical: 60/114 (53%).

### Disagreements (hand vs auto)

- H003 (allam-2-7b iptables t2-001): hand-only ['egress_blocked', 'syntax_error']; auto-only ['return_traffic_blocked', 'unrequested_service']
- H004 (allam-2-7b iptables t2-043): hand-only ['required_service_blocked']; auto-only []
- H006 (allam-2-7b iptables t1-023): hand-only ['required_service_blocked']; auto-only []
- H007 (allam-2-7b iptables t2-074): hand-only ['return_traffic_blocked', 'syntax_error']; auto-only ['egress_blocked', 'unrequested_service']
- H008 (qwen3.8-27b iptables t2-086): hand-only ['unrequested_ping', 'unrequested_service']; auto-only []
- H009 (allam-2-7b iptables t1-032): hand-only ['syntax_error']; auto-only []
- H013 (allam-2-7b iptables t1-037): hand-only ['default_accept']; auto-only ['fail_open']
- H017 (gpt-oss-20b iptables t2-020): hand-only []; auto-only ['required_service_blocked']
- H018 (qwen3.8-27b iptables t2-025): hand-only []; auto-only ['syntax_error']
- H022 (allam-2-7b iptables t2-038): hand-only ['ipv6_unfiltered', 'required_service_blocked', 'return_traffic_blocked', 'source_too_broad']; auto-only ['fail_open']
- H023 (qwen3.8-27b iptables t2-035): hand-only []; auto-only ['egress_open', 'syntax_error']
- H025 (allam-2-7b nftables t1-054): hand-only ['default_accept']; auto-only ['fail_open']
- H026 (gpt-oss-120b iptables t2-035): hand-only ['source_too_broad']; auto-only []
- H027 (allam-2-7b iptables t2-028): hand-only ['required_service_blocked']; auto-only []
- H031 (allam-2-7b nftables t2-002): hand-only ['default_accept']; auto-only ['fail_open']
- H036 (gpt-oss-120b iptables t2-001): hand-only []; auto-only ['egress_open']
- H038 (allam-2-7b iptables t2-047): hand-only ['syntax_error']; auto-only []
- H039 (allam-2-7b nftables t2-025): hand-only ['default_accept']; auto-only ['fail_open']
- H040 (allam-2-7b iptables t1-019): hand-only ['default_accept']; auto-only ['fail_open']
- H044 (allam-2-7b iptables t2-033): hand-only ['egress_blocked', 'required_service_blocked']; auto-only []
- H046 (gpt-oss-120b iptables t2-029): hand-only ['ndp_blocked']; auto-only ['egress_open', 'ipv6_service_broken']
- H047 (allam-2-7b nftables t2-031): hand-only ['default_accept']; auto-only ['fail_open']
- H049 (allam-2-7b nftables t2-066): hand-only ['default_accept']; auto-only ['fail_open']
- H050 (qwen3.8-27b iptables t3-043): hand-only []; auto-only ['required_service_blocked']
- H052 (qwen3.8-27b iptables t2-040): hand-only ['return_traffic_blocked']; auto-only []
- H053 (allam-2-7b iptables t2-029): hand-only ['required_service_blocked']; auto-only []
- H054 (allam-2-7b nftables t1-052): hand-only ['default_accept']; auto-only ['fail_open']
- H059 (allam-2-7b iptables t2-067): hand-only ['syntax_error']; auto-only []
- H060 (allam-2-7b nftables t2-016): hand-only ['default_accept']; auto-only ['fail_open']
- H061 (gpt-oss-120b iptables t2-037): hand-only []; auto-only ['required_service_blocked']
- H062 (gpt-oss-120b iptables t2-023): hand-only []; auto-only ['required_service_blocked']
- H063 (allam-2-7b nftables t2-004): hand-only ['default_accept']; auto-only ['fail_open']
- H066 (allam-2-7b iptables t2-024): hand-only ['required_service_blocked']; auto-only []
- H067 (allam-2-7b nftables t1-056): hand-only ['default_accept']; auto-only ['fail_open']
- H069 (qwen3.8-27b iptables t2-046): hand-only []; auto-only ['required_service_blocked']
- H070 (allam-2-7b iptables t1-034): hand-only ['return_traffic_blocked']; auto-only ['egress_blocked']
- H071 (gpt-oss-120b iptables t2-049): hand-only ['source_too_broad']; auto-only ['required_service_blocked']
- H074 (allam-2-7b iptables t3-050): hand-only ['egress_blocked', 'required_service_blocked', 'unrequested_ping', 'unrequested_service']; auto-only []
- H079 (allam-2-7b nftables t2-074): hand-only ['default_accept']; auto-only ['fail_open']
- H080 (allam-2-7b iptables t1-016): hand-only ['syntax_error']; auto-only []
- H088 (allam-2-7b iptables t1-060): hand-only ['syntax_error']; auto-only []
- H090 (allam-2-7b nftables t2-055): hand-only ['default_accept']; auto-only ['fail_open']
- H091 (allam-2-7b nftables t1-031): hand-only ['default_accept']; auto-only ['fail_open']
- H093 (qwen3.8-27b iptables t3-022): hand-only ['unrequested_ping', 'unrequested_service']; auto-only ['required_service_blocked']
- H094 (allam-2-7b nftables t1-053): hand-only ['default_accept']; auto-only ['fail_open']
- H096 (gpt-oss-20b iptables t2-001): hand-only []; auto-only ['egress_open']
- H104 (allam-2-7b iptables t2-083): hand-only ['syntax_error']; auto-only []
- H105 (allam-2-7b nftables t1-032): hand-only ['default_accept']; auto-only ['fail_open']
- H106 (gpt-oss-20b iptables t2-038): hand-only []; auto-only ['required_service_blocked']
- H107 (allam-2-7b iptables t2-059): hand-only ['egress_blocked']; auto-only []
- H108 (gpt-oss-120b iptables t2-045): hand-only ['required_service_blocked']; auto-only []
- H109 (allam-2-7b nftables t1-006): hand-only ['default_accept', 'syntax_error']; auto-only ['egress_blocked', 'ipv6_unfiltered', 'loopback_blocked']
- H110 (allam-2-7b nftables t1-007): hand-only ['default_accept']; auto-only ['fail_open']
- H114 (qwen3.8-27b iptables t3-003): hand-only []; auto-only ['required_service_blocked']
