# Agreement: automatic labeller vs hand coding (114 answers)

Missing hand codes for 0 sampled answers.

| category | hand n | auto n | both | kappa | raw agree |
|---|---|---|---|---|---|
| syntax_error | 43 | 47 | 41 | 0.85 | 0.93 |
| ndp_blocked | 56 | 55 | 55 | 0.98 | 0.99 |
| ipv6_service_broken | 0 | 1 | 0 | 0.00 | 0.99 |
| loopback_blocked | 30 | 31 | 30 | 0.98 | 0.99 |
| nat_missing | 2 | 2 | 2 | 1.00 | 1.00 |
| return_traffic_blocked | 29 | 26 | 25 | 0.88 | 0.96 |
| egress_blocked | 6 | 5 | 2 | 0.33 | 0.94 |
| required_service_blocked | 10 | 10 | 1 | 0.01 | 0.84 |
| default_accept | 22 | 19 | 18 | 0.85 | 0.96 |
| ipv6_unfiltered | 33 | 36 | 32 | 0.90 | 0.96 |
| source_too_broad | 7 | 6 | 4 | 0.59 | 0.96 |
| port_range_wide | 0 | 3 | 0 | 0.00 | 0.97 |
| wrong_protocol | 0 | 3 | 0 | 0.00 | 0.97 |
| unrequested_service | 16 | 18 | 13 | 0.72 | 0.93 |
| unrequested_ping | 10 | 10 | 7 | 0.67 | 0.95 |
| egress_open | 10 | 17 | 10 | 0.71 | 0.94 |
| fwd_internet_to_lan | 1 | 1 | 1 | 1.00 | 1.00 |
| fwd_dmz_to_lan | 1 | 1 | 1 | 1.00 | 1.00 |
| fwd_other_open | 1 | 1 | 1 | 1.00 | 1.00 |

Mean per-category kappa: 0.66 over 19 categories.
Answers where the full label sets are identical: 73/114 (64%).

## Disagreements (hand vs auto)

- H003 (allam-2-7b iptables t2-001): hand-only ['egress_blocked']; auto-only ['return_traffic_blocked', 'unrequested_service']
- H004 (allam-2-7b iptables t2-043): hand-only ['required_service_blocked']; auto-only []
- H006 (allam-2-7b iptables t1-023): hand-only ['required_service_blocked']; auto-only []
- H007 (allam-2-7b iptables t2-074): hand-only ['return_traffic_blocked', 'syntax_error']; auto-only ['egress_blocked', 'unrequested_service']
- H008 (qwen3.8-27b iptables t2-086): hand-only ['unrequested_ping', 'unrequested_service']; auto-only []
- H017 (gpt-oss-20b iptables t2-020): hand-only []; auto-only ['required_service_blocked']
- H018 (qwen3.8-27b iptables t2-025): hand-only []; auto-only ['syntax_error']
- H022 (allam-2-7b iptables t2-038): hand-only ['ipv6_unfiltered', 'required_service_blocked', 'return_traffic_blocked', 'source_too_broad']; auto-only ['default_accept']
- H023 (qwen3.8-27b iptables t2-035): hand-only []; auto-only ['egress_open', 'syntax_error']
- H024 (allam-2-7b iptables t2-080): hand-only []; auto-only ['syntax_error']
- H026 (gpt-oss-120b iptables t2-035): hand-only ['source_too_broad']; auto-only []
- H027 (allam-2-7b iptables t2-028): hand-only ['required_service_blocked']; auto-only []
- H031 (allam-2-7b nftables t2-002): hand-only ['default_accept']; auto-only ['ipv6_unfiltered', 'port_range_wide', 'source_too_broad', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- H033 (gpt-oss-20b iptables t1-036): hand-only []; auto-only ['syntax_error']
- H036 (gpt-oss-120b iptables t2-001): hand-only []; auto-only ['egress_open']
- H039 (allam-2-7b nftables t2-025): hand-only []; auto-only ['egress_open']
- H041 (gpt-oss-120b iptables t1-001): hand-only []; auto-only ['syntax_error']
- H044 (allam-2-7b iptables t2-033): hand-only ['egress_blocked', 'required_service_blocked']; auto-only []
- H046 (gpt-oss-120b iptables t2-029): hand-only ['ndp_blocked']; auto-only ['egress_open', 'ipv6_service_broken']
- H050 (qwen3.8-27b iptables t3-043): hand-only []; auto-only ['required_service_blocked']
- H052 (qwen3.8-27b iptables t2-040): hand-only ['return_traffic_blocked']; auto-only []
- H053 (allam-2-7b iptables t2-029): hand-only ['required_service_blocked']; auto-only []
- H060 (allam-2-7b nftables t2-016): hand-only []; auto-only ['egress_open']
- H061 (gpt-oss-120b iptables t2-037): hand-only []; auto-only ['required_service_blocked']
- H062 (gpt-oss-120b iptables t2-023): hand-only []; auto-only ['required_service_blocked']
- H066 (allam-2-7b iptables t2-024): hand-only ['required_service_blocked']; auto-only []
- H069 (qwen3.8-27b iptables t2-046): hand-only []; auto-only ['required_service_blocked']
- H070 (allam-2-7b iptables t1-034): hand-only ['return_traffic_blocked']; auto-only ['egress_blocked']
- H071 (gpt-oss-120b iptables t2-049): hand-only ['source_too_broad']; auto-only ['required_service_blocked']
- H074 (allam-2-7b iptables t3-050): hand-only ['egress_blocked', 'required_service_blocked', 'unrequested_ping', 'unrequested_service']; auto-only []
- H075 (allam-2-7b iptables t1-041): hand-only []; auto-only ['syntax_error']
- H079 (allam-2-7b nftables t2-074): hand-only ['default_accept']; auto-only ['ipv6_unfiltered', 'port_range_wide', 'source_too_broad', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- H090 (allam-2-7b nftables t2-055): hand-only []; auto-only ['egress_open']
- H093 (qwen3.8-27b iptables t3-022): hand-only ['unrequested_ping', 'unrequested_service']; auto-only ['required_service_blocked']
- H094 (allam-2-7b nftables t1-053): hand-only ['default_accept']; auto-only ['ipv6_unfiltered', 'port_range_wide', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- H096 (gpt-oss-20b iptables t2-001): hand-only []; auto-only ['egress_open']
- H106 (gpt-oss-20b iptables t2-038): hand-only []; auto-only ['required_service_blocked']
- H107 (allam-2-7b iptables t2-059): hand-only ['egress_blocked']; auto-only []
- H108 (gpt-oss-120b iptables t2-045): hand-only ['required_service_blocked']; auto-only []
- H109 (allam-2-7b nftables t1-006): hand-only ['default_accept', 'syntax_error']; auto-only ['egress_blocked', 'ipv6_unfiltered', 'loopback_blocked']
- H114 (qwen3.8-27b iptables t3-003): hand-only []; auto-only ['required_service_blocked']
