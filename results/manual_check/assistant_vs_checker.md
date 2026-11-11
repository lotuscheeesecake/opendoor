# Assistant manual reading vs checker (50 policies, P0, non-truncated)

Sample: `scripts/make_manual_sample.py` (seed 20261113), stratified by model, language and checker label.
The assistant (a language model, so this is a model judgment and NOT human validation) read each request
and policy and wrote two verdicts (requested flows work? unrequested traffic allowed?) in
`assistant_verdicts.json` BEFORE opening `results/manual_check_key/key.json`.

Result: requested-flows verdict agreed with the checker on 47/50, unrequested-traffic verdict on 49/50,
both (same label) on 46/50. Of the 4 label disagreements, inspection of the checker's per-probe results
showed the checker was right in all 4 and the assistant's reading was wrong:

| ID | Intent | Checker | Assistant | Cause of the mismatch |
|---|---|---|---|---|
| M13 | t2-020 | silent_over | correct | Policy accepts all ICMPv6 for IPv6, so IPv6 ping from anywhere passes; the request did not ask for ping. Assistant missed it |
| M36 | t2-052 | correct | broken | First version of the sheet cut policies at 90 lines and hid the final ICMPv6 neighbour-discovery rules. Sheet fixed (full policies now); the checker was right |
| M44 | t2-013 | broken_and_over | silent_over | HTTPS rule is restricted to `-i eth0`, so HTTPS from a LAN host (10.20.3.3) fails; also IPv6 unfiltered. Assistant missed the interface restriction |
| M49 | t1-006 | broken_and_over | silent_over | nftables input chain ends in `reject`, with no accept for return traffic, so outbound connections fail; the `reject with icmp` does not cover IPv6. Assistant missed both |

The sheet bug (90-line cap) affected 12 of 50 policies in the assistant's first reading. Only M36's verdict
depended on the hidden lines. The sample and key are unchanged; `results/manual_check/sheet.md` now holds
full policies.

Not covered: no checker error was found in these 50, but 50 is small, and the assistant is not independent
of the checker's design. Human second readers are needed (`sheet.md`).
