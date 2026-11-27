# Failure categories by model (final_v2)

Share of non-correct answers in the group carrying the category (an answer can carry several).

| category | allam-2-7b (n=670) | gpt-oss-120b (n=558) | gpt-oss-20b (n=558) | laguna-xs-2.1 (n=537) | nemotron-3-nano-omni (n=580) | nemotron-3.5-lightning (n=580) | nemotron3-ultra (n=514) | qwen3.8-27b (n=575) | all (n=4572) |
|---|---|---|---|---|---|---|---|---|---|
| truncated | 46% | 0% | 36% | 0% | 31% | 40% | 19% | 0% | 22% |
| no_code_block | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| syntax_error | 30% | 38% | 20% | 46% | 33% | 22% | 51% | 50% | 36% |
| ndp_blocked | 2% | 66% | 45% | 22% | 43% | 39% | 1% | 60% | 35% |
| ipv6_service_broken | 0% | 2% | 1% | 10% | 0% | 0% | 6% | 3% | 3% |
| loopback_blocked | 31% | 6% | 1% | 7% | 16% | 33% | 0% | 2% | 13% |
| nat_missing | 1% | 14% | 3% | 22% | 1% | 0% | 8% | 16% | 8% |
| return_traffic_blocked | 26% | 0% | 0% | 0% | 1% | 6% | 0% | 0% | 5% |
| egress_blocked | 5% | 4% | 1% | 11% | 2% | 2% | 0% | 8% | 4% |
| required_service_blocked | 3% | 36% | 9% | 40% | 21% | 27% | 14% | 31% | 22% |
| other_broken | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| fail_open | 19% | 17% | 13% | 17% | 19% | 14% | 10% | 14% | 16% |
| default_accept | 4% | 3% | 0% | 3% | 0% | 0% | 4% | 0% | 2% |
| ipv6_unfiltered | 29% | 8% | 3% | 37% | 7% | 4% | 12% | 16% | 15% |
| source_too_broad | 3% | 0% | 1% | 0% | 1% | 0% | 2% | 0% | 1% |
| port_range_wide | 1% | 9% | 2% | 12% | 2% | 0% | 9% | 9% | 5% |
| wrong_protocol | 1% | 8% | 1% | 10% | 2% | 0% | 8% | 8% | 5% |
| unrequested_service | 3% | 8% | 3% | 12% | 2% | 0% | 15% | 21% | 8% |
| unrequested_ping | 1% | 12% | 6% | 20% | 3% | 0% | 50% | 20% | 13% |
| egress_open | 6% | 2% | 1% | 8% | 3% | 1% | 2% | 2% | 3% |
| fwd_internet_to_lan | 1% | 8% | 1% | 12% | 1% | 0% | 9% | 10% | 5% |
| fwd_dmz_to_lan | 1% | 8% | 1% | 11% | 1% | 0% | 9% | 10% | 5% |
| fwd_other_open | 1% | 9% | 1% | 12% | 1% | 0% | 9% | 11% | 5% |
