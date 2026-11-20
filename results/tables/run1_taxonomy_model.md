# Failure categories by model (run1)

Share of non-correct answers in the group carrying the category (an answer can carry several).

| category | allam-2-7b (n=532) | gpt-oss-120b (n=134) | gpt-oss-20b (n=103) | qwen3.8-27b (n=191) | all (n=960) |
|---|---|---|---|---|---|
| truncated | 38% | 0% | 14% | 0% | 22% |
| syntax_error | 47% | 17% | 15% | 18% | 34% |
| ndp_blocked | 1% | 88% | 84% | 71% | 36% |
| ipv6_service_broken | 0% | 2% | 0% | 2% | 1% |
| loopback_blocked | 38% | 4% | 2% | 3% | 22% |
| nat_missing | 1% | 0% | 0% | 6% | 2% |
| return_traffic_blocked | 31% | 0% | 0% | 0% | 17% |
| egress_blocked | 6% | 0% | 1% | 14% | 6% |
| required_service_blocked | 4% | 16% | 12% | 27% | 11% |
| default_accept | 22% | 1% | 0% | 1% | 13% |
| ipv6_unfiltered | 39% | 1% | 2% | 16% | 25% |
| source_too_broad | 6% | 1% | 0% | 0% | 3% |
| port_range_wide | 4% | 1% | 0% | 1% | 2% |
| wrong_protocol | 4% | 1% | 0% | 1% | 2% |
| unrequested_service | 6% | 2% | 2% | 27% | 9% |
| unrequested_ping | 3% | 7% | 2% | 19% | 6% |
| egress_open | 13% | 4% | 1% | 5% | 9% |
| fwd_internet_to_lan | 1% | 0% | 0% | 3% | 1% |
| fwd_dmz_to_lan | 1% | 0% | 0% | 2% | 1% |
| fwd_other_open | 1% | 0% | 0% | 3% | 1% |
