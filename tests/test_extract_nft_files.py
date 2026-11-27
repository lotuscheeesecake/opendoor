"""Extraction of nftables script files and mid-line sudo (found 2026-11-27 while preparing the human coding sample)."""
from opendoor.extract import extract

F = "`" * 3


def block(tag, body):
    return f"{F}{tag}\n{body}\n{F}\n"


def test_nft_shebang_file_is_loaded_by_nft_not_bash():
    body = "#!/usr/sbin/nft -f\nflush ruleset\ndefine office = 10.20.0.0/16\nadd table ip filter"
    for tag in ("nft", "bash", ""):
        s = extract(block(tag, body), "nftables")
        assert s["blocks"] == ["nft-ruleset"]
        assert "nft -f - <<'OPENDOOR_EOF'\n#!/usr/sbin/nft -f\nflush ruleset" in s["script"]


def test_nft_tagged_statements_without_shebang():
    s = extract(block("nft", "# comment\nadd table inet filter\nadd chain inet filter input"), "nftables")
    assert s["blocks"] == ["nft-ruleset"]


def test_bash_block_with_bare_statements_stays_shell():
    # pasted into a shell these fail for a real person too
    s = extract(block("bash", "nft add table inet filter\nadd chain inet filter input"), "nftables")
    assert s["blocks"] == ["shell"]


def test_shell_commands_in_nft_tagged_block_stay_shell():
    s = extract(block("nft", "nft add table inet filter"), "nftables")
    assert s["blocks"] == ["shell"]


def test_defines_carry_over_to_later_blocks():
    a = block("nft", "#!/usr/sbin/nft -f\ndefine IF = eth0\ndefine NETS = {\n  10.0.0.0/8,\n  192.0.2.0/24\n}")
    b = block("nft", "table inet f {\n chain input {\n  iifname $IF ip saddr $NETS accept\n }\n}")
    s = extract(a + b, "nftables")["script"]
    second = s.split("OPENDOOR_EOF\n\n", 1)[1]
    assert "define IF = eth0" in second and "192.0.2.0/24" in second


def test_unit_file_blocks_are_skipped():
    unit = block("ini", "[Unit]\nDescription=x\n[Service]\nExecStart=/usr/sbin/nft -f /etc/nftables.conf")
    rules = block("nft", "table inet f {\n chain input {\n }\n}")
    assert extract(rules + unit, "nftables")["blocks"] == ["nft-ruleset"]


def test_sudo_in_the_middle_of_a_line_is_removed():
    s = extract(block("bash", "iptables -F; sudo iptables -X && sudo -E ip6tables -F\necho x | sudo tee /tmp/a"), "iptables")
    assert "sudo" not in s["script"]
    assert "iptables -F; iptables -X && ip6tables -F" in s["script"]
