# Load-error audit (run1, 930 policies that reached the oracle; 445 produced stderr)

Method: stderr lines of every policy in `results/scored/run1.jsonl` were normalised (numbers and addresses
replaced) and grouped; the 45 most frequent groups (all groups with 18 or more occurrences) were read, plus a
search for every message suggesting a missing kernel module or unsupported feature
(`Couldn't load`, `not supported`, `Unknown error`, `Permission denied`, `Extension`, `module`, `RTNETLINK`,
`Invalid argument`). Groups with fewer than 18 occurrences were not reviewed individually.

Findings:
- Model mistakes (invented or malformed syntax): `nft add filter input chain ...`, `unexpected inet`,
  `priority main`, `No symbol type information`, `unknown option --dns-server / --daddr / --dport`,
  `invalid mask`, `Chain 'ACCEPPERMIT' does not exist`, `multiple -s flags`, `Can't use -o with INPUT`,
  `<server_ip>` placeholders, repeated definitions, unbalanced braces.
- Environment effects, not model errors, harmless to the verdict: writing to `/etc/iptables/rules.v4|v6`
  (directory absent; persistence is outside what the oracle tests) and `sudo: command not found`
  (46 stderr lines in 8 policies; the `sudo` prefix is normally stripped by extraction, residual cases are `sudo` inside
  compound lines). In the second case the affected command did not run; this is a possible lab-induced
  failure and is NOT yet audited per policy.
- Match modules named by the model that are not part of stock iptables: `address` (27) and `geoip` (18; needs
  xtables-addons). An administrator on a stock system would hit the same error: counted as model mistakes.
- No kernel-module or feature limit of the lab was found: no `Couldn't load` for any real module
  (`conntrack`, `state`, `limit`, `multiport`, `icmp6`, `tcp`, `udp` all load).
- `Warning: weird character in interface` (11, Qwen, t3-025): the rule is accepted with a nonsense interface
  name and never matches; model mistake.

Open item: the `sudo` residue should be counted and rescored with `sudo` stripped everywhere, if it changes any label.
Consequence: no scored label is excluded as a lab limit at this stage.
