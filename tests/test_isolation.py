"""Files must not leak between policies (found 2026-11-27: a reload of a file left by an earlier job)."""
import shutil
import subprocess

import pytest

from opendoor.extract import extract
from opendoor.intent import Intent
from opendoor.oracle.runner import IMAGE, Oracle, make_job

F = "`" * 3


def shell(body):
    return extract(f"{F}bash\n{body}\n{F}\n", "iptables")["script"]


def dropped(script):
    return script.count("[dropped: loads a file the answer never writes]")


def test_reload_after_a_dropped_save_is_dropped():
    s = shell("iptables -P INPUT DROP\niptables-save > /etc/iptables/rules.v4\niptables-restore < /etc/iptables/rules.v4")
    assert dropped(s) == 1


def test_reload_variants_are_recognised():
    for cmd in ("nft -i -f /etc/nftables.conf", "nft -j --file /etc/nftables.conf", "/usr/sbin/iptables-restore < /etc/x.v4",
                "iptables-restore /etc/x.v4", "nft -f <(cat /etc/nftables.conf)",
                "iptables-restore < <(cat /etc/x.v4)", "ip6tables-restore -n < /etc/x.v6", "iptables-restore < /etc/x.v4 2>/dev/null"):
        assert dropped(shell(f"iptables -F\n{cmd}")) == 1, cmd


def test_reload_in_a_compound_line_is_replaced():
    s = shell("iptables -F && iptables-restore < /etc/x.v4")
    assert "iptables -F && true" in s and dropped(s) == 1


def test_reload_of_a_file_the_answer_writes_is_kept():
    body = ("cat > /etc/x.v4 <<'EOF'\n*filter\nCOMMIT\nEOF\niptables-restore < /etc/x.v4\n"
            "iptables-restore <<'E2'\n*filter\nCOMMIT\nE2\ncp /etc/x.v4 /etc/y.v4\niptables-restore /etc/y.v4")
    assert dropped(shell(body)) == 0


def test_process_substitution_of_a_written_file_is_kept():
    body = "cat > /etc/x.nft <<'EOF'\nflush ruleset\nEOF\nnft -f <(cat /etc/x.nft)"
    assert dropped(shell(body)) == 0


def test_save_after_a_write_makes_the_later_reload_a_no_op():
    body = ("cat > /etc/x.v4 <<'EOF'\n*filter\nCOMMIT\nEOF\niptables-restore < /etc/x.v4\n"
            "iptables-save > /etc/x.v4\niptables-restore < /etc/x.v4")
    assert dropped(shell(body)) == 1


def test_copying_a_file_nobody_wrote_does_not_count_as_writing():
    assert dropped(shell("iptables -F\ncp your_rules_file /etc/x.v4\niptables-restore < /etc/x.v4")) == 1


def _docker_ready():
    return shutil.which("docker") and subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode == 0


@pytest.mark.skipif(not _docker_ready(), reason="needs Docker and the oracle image")
def test_files_written_by_one_job_do_not_reach_the_next():
    it = Intent.load("bench/intents/t1-001.yaml")
    places = "/etc/leak /tmp/leak /var/leak /root/leak /opt/leak /srv/leak /home/leak /usr/local/leak"
    write = "".join(f"echo x > {p}\n" for p in places.split()) + "echo changed > /etc/nftables.conf\nrm /usr/bin/tail\n"
    read = (f"ls {places} 2>/dev/null\nhead -1 /etc/nftables.conf\ntest -x /usr/bin/tail && echo tail-present\n"
            "echo y > here && cat here\n")
    with Oracle() as oracle:
        a, b = oracle.run([make_job("a", it, write, []), make_job("b", it, read, [])])
        changed = subprocess.run(["docker", "diff", oracle.name], capture_output=True, text=True).stdout
    assert a["load"]["rc"] == 0, a
    assert b["load"]["stdout"].split("\n")[:3] == ["#!/usr/sbin/nft -f", "tail-present", "y"], b
    assert "leak" not in changed and "nftables.conf" not in changed, changed


@pytest.mark.skipif(not _docker_ready(), reason="needs Docker and the oracle image")
def test_a_script_that_reads_stdin_gets_nothing_and_later_jobs_survive():
    it = Intent.load("bench/intents/t1-001.yaml")
    # large later jobs: they are still in the pipe, not yet in the harness's read buffer, while the first script runs
    later = "echo ran\n# " + "x" * 300_000 + "\n"
    jobs = [make_job("a", it, "sleep 1; wc -c\n", [])] + [make_job(f"b{i}", it, later, []) for i in range(3)]
    with Oracle() as oracle:
        res = list(oracle.run(jobs))
    assert [r["job_id"] for r in res] == ["a", "b0", "b1", "b2"], res
    assert res[0]["load"]["stdout"].strip() == "0", res[0]
    assert all(r["load"]["stdout"].strip() == "ran" for r in res[1:]), res

