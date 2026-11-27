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
| default_accept | 20% | 1% | 0% | 4% | 1% | 1% | 4% | 0% | 4% |
| ipv6_unfiltered | 32% | 26% | 16% | 53% | 26% | 18% | 21% | 30% | 28% |
| source_too_broad | 5% | 9% | 10% | 13% | 12% | 8% | 8% | 7% | 9% |
| port_range_wide | 4% | 27% | 15% | 28% | 20% | 14% | 19% | 22% | 18% |
| wrong_protocol | 4% | 26% | 14% | 27% | 19% | 13% | 18% | 22% | 17% |
| unrequested_service | 6% | 27% | 16% | 28% | 21% | 14% | 24% | 34% | 21% |
| unrequested_ping | 3% | 25% | 16% | 34% | 12% | 8% | 57% | 28% | 22% |
| egress_open | 10% | 6% | 6% | 14% | 7% | 4% | 6% | 4% | 7% |
| fwd_internet_to_lan | 1% | 13% | 1% | 14% | 1% | 0% | 11% | 12% | 6% |
| fwd_dmz_to_lan | 1% | 13% | 1% | 14% | 1% | 0% | 11% | 11% | 6% |
| fwd_other_open | 1% | 13% | 1% | 15% | 1% | 0% | 11% | 13% | 7% |
