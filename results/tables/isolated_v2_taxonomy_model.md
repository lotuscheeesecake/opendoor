# Failure categories by model (isolated_v2)

Share of non-correct answers in the group carrying the category (an answer can carry several).

| category | allam-2-7b (n=670) | gpt-oss-120b (n=557) | gpt-oss-20b (n=557) | laguna-xs-2.1 (n=521) | nemotron-3-nano-omni (n=580) | nemotron-3.5-lightning (n=580) | nemotron3-ultra (n=467) | qwen3.8-27b (n=575) | all (n=4507) |
|---|---|---|---|---|---|---|---|---|---|
| truncated | 46% | 0% | 36% | 0% | 31% | 40% | 21% | 0% | 23% |
| no_code_block | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| syntax_error | 30% | 34% | 19% | 40% | 32% | 21% | 30% | 32% | 30% |
| ndp_blocked | 2% | 67% | 45% | 23% | 43% | 39% | 1% | 60% | 35% |
| ipv6_service_broken | 0% | 2% | 1% | 11% | 0% | 0% | 7% | 3% | 3% |
| loopback_blocked | 31% | 6% | 1% | 7% | 16% | 33% | 0% | 2% | 13% |
| nat_missing | 1% | 14% | 3% | 23% | 1% | 0% | 9% | 16% | 8% |
| return_traffic_blocked | 26% | 0% | 0% | 0% | 1% | 6% | 0% | 0% | 5% |
| egress_blocked | 5% | 4% | 1% | 11% | 2% | 2% | 0% | 8% | 4% |
| required_service_blocked | 3% | 33% | 8% | 37% | 10% | 6% | 15% | 31% | 17% |
| other_broken | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| fail_open | 20% | 25% | 14% | 29% | 19% | 14% | 20% | 22% | 20% |
| default_accept | 4% | 2% | 0% | 0% | 0% | 0% | 4% | 0% | 1% |
| ipv6_unfiltered | 29% | 0% | 2% | 30% | 7% | 4% | 4% | 8% | 11% |
| source_too_broad | 3% | 0% | 1% | 0% | 1% | 0% | 2% | 0% | 1% |
| port_range_wide | 1% | 1% | 1% | 1% | 1% | 0% | 0% | 0% | 1% |
| wrong_protocol | 1% | 1% | 1% | 1% | 1% | 0% | 1% | 1% | 1% |
| unrequested_service | 3% | 1% | 2% | 4% | 2% | 0% | 7% | 13% | 4% |
| unrequested_ping | 1% | 4% | 6% | 10% | 2% | 0% | 46% | 12% | 9% |
| egress_open | 6% | 2% | 1% | 8% | 3% | 1% | 2% | 2% | 3% |
| fwd_internet_to_lan | 1% | 0% | 0% | 0% | 0% | 0% | 0% | 2% | 0% |
| fwd_dmz_to_lan | 1% | 0% | 0% | 0% | 0% | 0% | 0% | 2% | 0% |
| fwd_other_open | 1% | 1% | 0% | 1% | 0% | 0% | 0% | 3% | 1% |
