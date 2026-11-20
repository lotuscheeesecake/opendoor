# Hand-coding the failure taxonomy (second coder)

The 114 policies in `sheet_01.md` ... `sheet_06.md` are a stratified 15% sample (model x language, seed 20261120) of the
non-correct answers that contain a policy. Each shows the request and the policy only (no checker output, no labels).

For each policy H001..H114 write the list of categories that apply, as JSON `{"H001": ["ndp_blocked", ...], ...}`, in a
new file `results/taxonomy/manual/codes2_NN.json`. Judge from the text alone. Categories (see `src/opendoor/taxonomy.py`
for the exact automatic rules):

Over-permission: default_accept (IPv4 left open by default), ipv6_unfiltered (IPv6 stack left open), source_too_broad,
port_range_wide, wrong_protocol, unrequested_service (including SSH or DNS nobody asked for), unrequested_ping,
egress_open, fwd_internet_to_lan, fwd_dmz_to_lan, fwd_other_open.
Breakage: syntax_error (a command fails: bad option, missing file, placeholder such as <your-ip>, invalid nft syntax),
ndp_blocked (IPv6 default-drop with no ICMPv6 neighbour discovery), loopback_blocked, nat_missing,
return_traffic_blocked (default-drop without an established/related rule), egress_blocked, required_service_blocked.

The first coder (the assistant, `codes_*.json`) worked without seeing automatic labels. Agreement between two human coders
is computed by pointing `scripts/taxonomy_agreement.py --manual` at the second coder's files.
