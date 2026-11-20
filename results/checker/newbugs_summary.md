# New seeded bugs, held-out probes (run v2)

Source: results/checker/newbugs_heldout_v2.jsonl. A job passes when the checker's label is the one the bug should cause.

| bug | scenario | jobs | detected with partition probes | detected with base probes only |
|---|---|---|---|---|
| slash8 | T3 | 100 | 100 (100%) | 100 (100%) |
| slash8 | host (T1,T2) | 180 | 180 (100%) | 180 (100%) |
| stray_port | T3 | 100 | 100 (100%) | 0 (0%) |
| stray_port | host (T1,T2) | 300 | 300 (100%) | 0 (0%) |
| wide_range | T3 | 100 | 100 (100%) | 100 (100%) |
| wide_range | host (T1,T2) | 300 | 300 (100%) | 300 (100%) |

Seeded-bug jobs: 1080; partition probes detect 1080, base probes only 680.
Reference-policy jobs in the same file: 400, all correct: 400.
