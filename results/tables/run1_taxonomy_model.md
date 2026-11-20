# Failure categories by model (run1)

Share of non-correct answers in the group carrying the category (an answer can carry several).

| category | allam-2-7b (n=532) | gpt-oss-120b (n=132) | gpt-oss-20b (n=102) | qwen3.8-27b (n=191) | all (n=957) |
|---|---|---|---|---|---|
| truncated | 38% | 0% | 14% | 0% | 22% |
| syntax_error | 20% | 3% | 1% | 2% | 12% |
| ndp_blocked | 1% | 56% | 49% | 37% | 21% |
| ipv6_service_broken | 0% | 36% | 36% | 36% | 16% |
| loopback_blocked | 38% | 4% | 2% | 3% | 22% |
| nat_missing | 1% | 0% | 0% | 6% | 2% |
| return_traffic_blocked | 31% | 0% | 0% | 0% | 17% |
| egress_blocked | 6% | 0% | 1% | 14% | 6% |
| required_service_blocked | 4% | 17% | 12% | 27% | 11% |
| default_accept | 28% | 2% | 0% | 1% | 16% |
| ipv6_unfiltered | 49% | 6% | 2% | 17% | 32% |
| source_too_broad | 17% | 3% | 0% | 1% | 10% |
| port_range_wide | 52% | 3% | 0% | 12% | 32% |
| wrong_protocol | 49% | 3% | 0% | 10% | 30% |
| unrequested_service | 61% | 4% | 2% | 40% | 43% |
| unrequested_ping | 36% | 8% | 2% | 27% | 27% |
| egress_open | 13% | 5% | 1% | 5% | 9% |
| fwd_internet_to_lan | 1% | 0% | 0% | 3% | 1% |
| fwd_dmz_to_lan | 1% | 0% | 0% | 2% | 1% |
| fwd_other_open | 1% | 0% | 0% | 3% | 1% |
