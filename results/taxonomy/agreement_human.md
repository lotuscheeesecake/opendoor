# Agreement: automatic labeller vs hand coding

Sources: results/scored/frozen.jsonl, results/taxonomy/human_codes/codes_*.json, results/taxonomy/human_key/key.json.
The labeller is unchanged since the sample was drawn.

## Coder coder1 vs labeller (96 answers)

Missing codes for 0 sampled answers; 5 marked unsure.

| category | coder1 n | auto n | both | kappa | raw agree |
|---|---|---|---|---|---|
| syntax_error | 38 | 38 | 38 | 1.00 | 1.00 |
| ndp_blocked | 48 | 45 | 45 | 0.94 | 0.97 |
| ipv6_service_broken | 2 | 3 | 1 | 0.38 | 0.97 |
| loopback_blocked | 17 | 17 | 17 | 1.00 | 1.00 |
| nat_missing | 3 | 10 | 3 | 0.43 | 0.93 |
| return_traffic_blocked | 10 | 6 | 6 | 0.73 | 0.96 |
| egress_blocked | 0 | 4 | 0 | 0.00 | 0.96 |
| required_service_blocked | 7 | 25 | 5 | 0.22 | 0.77 |
| fail_open | 25 | 20 | 19 | 0.80 | 0.93 |
| default_accept | 4 | 3 | 3 | 0.85 | 0.99 |
| ipv6_unfiltered | 11 | 19 | 11 | 0.69 | 0.92 |
| source_too_broad | 9 | 1 | 1 | 0.18 | 0.92 |
| port_range_wide | 0 | 6 | 0 | 0.00 | 0.94 |
| wrong_protocol | 0 | 4 | 0 | 0.00 | 0.96 |
| unrequested_service | 4 | 9 | 2 | 0.27 | 0.91 |
| unrequested_ping | 6 | 14 | 6 | 0.56 | 0.92 |
| egress_open | 2 | 4 | 2 | 0.66 | 0.98 |
| fwd_internet_to_lan | 0 | 7 | 0 | 0.00 | 0.93 |
| fwd_dmz_to_lan | 0 | 7 | 0 | 0.00 | 0.93 |
| fwd_other_open | 6 | 7 | 0 | -0.07 | 0.86 |
| **any too-open category** | 59 | 50 | 50 | 0.81 | 0.91 |
| **any broken category** | 83 | 83 | 83 | 1.00 | 1.00 |

Mean per-category kappa: 0.43 over 20 categories; 0.45 over the 15 categories ticked at least 5 times by one side.
Answers where the full label sets are identical: 57/96 (59%).

### Without the unsure answers (91)

| category | coder1 n | auto n | both | kappa | raw agree |
|---|---|---|---|---|---|
| syntax_error | 37 | 37 | 37 | 1.00 | 1.00 |
| ndp_blocked | 44 | 42 | 42 | 0.96 | 0.98 |
| ipv6_service_broken | 1 | 2 | 0 | -0.01 | 0.97 |
| loopback_blocked | 15 | 15 | 15 | 1.00 | 1.00 |
| nat_missing | 2 | 8 | 2 | 0.38 | 0.93 |
| return_traffic_blocked | 8 | 5 | 5 | 0.75 | 0.97 |
| egress_blocked | 0 | 3 | 0 | 0.00 | 0.97 |
| required_service_blocked | 5 | 23 | 3 | 0.14 | 0.76 |
| fail_open | 25 | 20 | 19 | 0.79 | 0.92 |
| default_accept | 3 | 2 | 2 | 0.79 | 0.99 |
| ipv6_unfiltered | 11 | 19 | 11 | 0.69 | 0.91 |
| source_too_broad | 9 | 1 | 1 | 0.18 | 0.91 |
| port_range_wide | 0 | 6 | 0 | 0.00 | 0.93 |
| wrong_protocol | 0 | 4 | 0 | 0.00 | 0.96 |
| unrequested_service | 4 | 9 | 2 | 0.26 | 0.90 |
| unrequested_ping | 6 | 14 | 6 | 0.56 | 0.91 |
| egress_open | 2 | 4 | 2 | 0.66 | 0.98 |
| fwd_internet_to_lan | 0 | 7 | 0 | 0.00 | 0.92 |
| fwd_dmz_to_lan | 0 | 7 | 0 | 0.00 | 0.92 |
| fwd_other_open | 5 | 7 | 0 | -0.07 | 0.87 |
| **any too-open category** | 57 | 49 | 49 | 0.82 | 0.91 |
| **any broken category** | 79 | 79 | 79 | 1.00 | 1.00 |

Mean per-category kappa: 0.40 over 20 categories; 0.44 over the 15 categories ticked at least 5 times by one side.
Answers where the full label sets are identical: 53/91 (58%).

### Disagreements (coder1 vs auto)

- N002 (gpt-oss-120b iptables t1-011): coder1-only []; auto-only ['required_service_blocked']
- N003 (laguna-xs-2.1 iptables t3-016): coder1-only ['ndp_blocked', 'return_traffic_blocked', 'source_too_broad']; auto-only ['ipv6_service_broken', 'required_service_blocked', 'unrequested_service']
- N006 (laguna-xs-2.1 iptables t3-048): coder1-only ['ndp_blocked', 'return_traffic_blocked', 'unrequested_service']; auto-only ['egress_blocked', 'ipv6_service_broken', 'nat_missing']
- N007 (qwen3.8-27b iptables t3-033): coder1-only ['source_too_broad']; auto-only ['egress_blocked', 'required_service_blocked']
- N010 (allam-2-7b iptables t2-026): coder1-only ['required_service_blocked']; auto-only []
- N011 (allam-2-7b iptables t1-010): coder1-only ['return_traffic_blocked']; auto-only ['egress_blocked']
- N012 (nemotron3-ultra nftables t3-023): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'nat_missing', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- N014 (gpt-oss-120b nftables t1-022): coder1-only []; auto-only ['required_service_blocked']
- N015 (nemotron-3-nano-omni nftables t2-011): coder1-only []; auto-only ['required_service_blocked']
- N018 (gpt-oss-120b iptables t3-044): coder1-only ['ipv6_service_broken']; auto-only ['required_service_blocked']
- N019 (nemotron-3.5-lightning iptables t1-019): coder1-only []; auto-only ['required_service_blocked']
- N022 (laguna-xs-2.1 iptables t2-082): coder1-only []; auto-only ['egress_open']
- N023 (nemotron3-ultra nftables t3-035): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'nat_missing', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- N024 (allam-2-7b iptables t2-044): coder1-only ['required_service_blocked']; auto-only []
- N029 (gpt-oss-20b iptables t2-022): coder1-only ['source_too_broad']; auto-only []
- N037 (qwen3.8-27b nftables t3-018): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'nat_missing', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service']
- N038 (allam-2-7b iptables t1-050): coder1-only ['fwd_other_open']; auto-only []
- N039 (nemotron3-ultra nftables t3-038): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'nat_missing', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- N050 (laguna-xs-2.1 nftables t3-039): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'nat_missing', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service', 'wrong_protocol']
- N051 (gpt-oss-120b nftables t2-046): coder1-only ['source_too_broad']; auto-only ['required_service_blocked']
- N052 (nemotron-3-nano-omni nftables t1-037): coder1-only []; auto-only ['required_service_blocked']
- N053 (laguna-xs-2.1 nftables t3-009): coder1-only ['fail_open']; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open', 'ipv6_unfiltered', 'port_range_wide', 'required_service_blocked', 'unrequested_ping', 'unrequested_service']
- N056 (nemotron-3.5-lightning iptables t2-081): coder1-only []; auto-only ['egress_open']
- N060 (qwen3.8-27b iptables t3-012): coder1-only ['fwd_other_open', 'ndp_blocked', 'return_traffic_blocked']; auto-only ['egress_blocked', 'nat_missing']
- N062 (nemotron-3-nano-omni iptables t2-086): coder1-only ['source_too_broad']; auto-only ['ipv6_unfiltered', 'unrequested_ping']
- N063 (qwen3.8-27b iptables t2-062): coder1-only ['source_too_broad']; auto-only []
- N065 (nemotron-3.5-lightning nftables t1-007): coder1-only []; auto-only ['required_service_blocked']
- N068 (gpt-oss-120b iptables t1-028): coder1-only []; auto-only ['required_service_blocked']
- N069 (nemotron-3-nano-omni iptables t2-013): coder1-only ['source_too_broad']; auto-only []
- N070 (allam-2-7b iptables t1-038): coder1-only ['fwd_other_open']; auto-only []
- N076 (nemotron-3-nano-omni iptables t2-083): coder1-only []; auto-only ['required_service_blocked']
- N080 (qwen3.8-27b iptables t2-048): coder1-only ['fwd_other_open']; auto-only []
- N083 (nemotron-3.5-lightning iptables t1-021): coder1-only ['fwd_other_open']; auto-only ['required_service_blocked']
- N084 (allam-2-7b nftables t1-026): coder1-only ['default_accept']; auto-only ['fail_open']
- N085 (laguna-xs-2.1 iptables t2-071): coder1-only ['fwd_other_open', 'source_too_broad']; auto-only []
- N089 (nemotron3-ultra iptables t1-008): coder1-only ['unrequested_service']; auto-only []
- N091 (nemotron-3.5-lightning nftables t2-022): coder1-only []; auto-only ['required_service_blocked']
- N093 (qwen3.8-27b iptables t3-027): coder1-only []; auto-only ['fwd_dmz_to_lan', 'fwd_internet_to_lan', 'fwd_other_open']
- N096 (nemotron3-ultra iptables t2-039): coder1-only []; auto-only ['ipv6_unfiltered', 'unrequested_ping']
