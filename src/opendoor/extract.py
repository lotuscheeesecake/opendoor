"""Pull a runnable policy script out of a free-form LLM answer.

Admins paste what the model gives them, so we try to run the answer the way a person would:
every relevant code block, in order. Handled shapes:

  * shell blocks with iptables / ip6tables / nft commands (incl. `sudo`, `$ ` prompts, variables, loops)
  * iptables-restore files (*filter ... COMMIT), routed to iptables-restore or ip6tables-restore
  * bare nftables rulesets (table ... { chain ... }), loaded with `nft -f -`
  * shell blocks that write a config file with a heredoc and then load it

Lines that only install packages, enable services, save, list or print are dropped; they would
not change the running policy and would only add noise to the error log.
"""
from __future__ import annotations

import re

FENCE = re.compile(r"```[ \t]*([\w+-]*)[^\n]*\n(.*?)```", re.S)
FW_CMD = re.compile(r"^\s*(?:sudo\s+(?:-\S+\s+)*)?(?:/s?bin/|/usr/s?bin/)?"
                    r"(iptables|ip6tables|iptables-restore|ip6tables-restore|iptables-nft|ip6tables-nft|nft)\b")
DROP_CMD = re.compile(r"^\s*(?:sudo\s+)?(apt|apt-get|yum|dnf|pacman|systemctl|service|netfilter-persistent|"
                      r"iptables-save|ip6tables-save|modprobe|ufw|firewall-cmd|reboot|watch|less|more)\b")
LIST_CMD = re.compile(r"^\s*(?:sudo\s+)?(iptables|ip6tables)\s+(-[LSnvx]+\b|--list)|^\s*(?:sudo\s+)?nft\s+list\b")
INLINE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
MUTATING = re.compile(r"\s(-[AIPNRDFXZ]|--append|--insert|--policy|-t\s+\w+)\s|\bnft\s+(add|insert|create|flush|delete|-f)\b")
V6_HINT = re.compile(r"ipv6-icmp|icmpv6|\b[0-9a-f]{1,4}:[0-9a-f:]*:[0-9a-f:]*(/\d+)?\b|rules\.v6|ip6tables", re.I)


def _clean_shell(block: str) -> str:
    out = []
    for raw in block.splitlines():
        line = raw.rstrip()
        line = re.sub(r"^\s*\$\s+", "", line)                        # "$ iptables ..."
        line = re.sub(r"^(\s*)sudo\s+(?:-\S+\s+)*", r"\1", line)      # sudo prefix
        line = re.sub(r"^\s*#\s+(?=(iptables|ip6tables|nft)\s)", "", line)  # "# iptables ..." root prompt
        if DROP_CMD.match(line) or LIST_CMD.match(line):
            out.append("# [dropped] " + line)
            continue
        out.append(line)
    return "\n".join(out)


def _is_restore(block: str) -> bool:
    return bool(re.search(r"^\s*\*filter\b", block, re.M)) and "COMMIT" in block


def _is_nft_ruleset(block: str) -> bool:
    return bool(re.search(r"^\s*table\s+(inet|ip|ip6|bridge|arp|netdev)\b", block, re.M)) and "chain" in block \
        and not FW_CMD.search(block) and not re.search(r"^\s*nft\s+-f\b", block, re.M)


def _has_fw_cmd(block: str) -> bool:
    return any(FW_CMD.match(l) for l in block.splitlines())


def extract(answer: str, lang: str) -> dict:
    """Return {"script": str, "status": "ok"|"no_policy", "blocks": [kinds]}."""
    # reasoning models may put drafts inside <think> ... </think>; only the final answer counts
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.S)
    answer = re.sub(r"^.*?</think>", "", answer, flags=re.S) if "</think>" in answer else answer
    # Walk the answer in document order: fenced blocks, plus rule-changing commands written as
    # inline code in prose or tables (e.g. "| SSH | `iptables -A INPUT -p tcp --dport 22 -j ACCEPT` |").
    blocks, pos = [], 0
    for m in list(FENCE.finditer(answer)) + [None]:
        text = answer[pos:m.start()] if m else answer[pos:]
        inline = [c.strip() for c in INLINE.findall(text) if FW_CMD.match(c) and MUTATING.search(c + " ")]
        if inline:
            blocks.append(("inline", "\n".join(inline), text[-160:]))
        if m:
            blocks.append((m.group(1).lower(), m.group(2), answer[max(0, m.start() - 160):m.start()]))
            pos = m.end()
    if not blocks:  # no code at all: take command lines from the plain text
        lines = [l for l in answer.splitlines() if FW_CMD.match(l)]
        blocks = [("sh", "\n".join(lines), "")] if lines else []

    parts, kinds = [], []
    restore_seen = 0
    for tag, body, before in blocks:
        if lang == "iptables":
            if _has_fw_cmd(body):   # shell (may itself feed restore files via heredocs)
                parts.append(_clean_shell(body))
                kinds.append("shell")
            elif _is_restore(body):
                v6 = bool(re.search(r"v6|ip6tables|ipv6", before, re.I)) or bool(V6_HINT.search(body)) \
                    or (restore_seen >= 1 and not re.search(r"v4|ipv4", before, re.I))
                cmd = "ip6tables-restore" if v6 else "iptables-restore"
                parts.append(f"{cmd} <<'OPENDOOR_EOF'\n{body.strip()}\nOPENDOOR_EOF")
                kinds.append(cmd)
                restore_seen += 1
        else:  # nftables
            if _is_nft_ruleset(body):
                parts.append(f"nft -f - <<'OPENDOOR_EOF'\n{body.strip()}\nOPENDOOR_EOF")
                kinds.append("nft-ruleset")
            elif _has_fw_cmd(body) or re.search(r"\bnft\s+-f\b", body):
                parts.append(_clean_shell(body))
                kinds.append("shell")
    if not parts:
        return {"script": "", "status": "no_policy", "blocks": []}
    script = _drop_unwritten_loads("\n\n".join(parts))
    script = re.sub(r"\A\s*#![^\n]*\n", "", script)   # keep one shebang when a policy is fed back in
    return {"script": "#!/bin/bash\n" + script + "\n", "status": "ok", "blocks": kinds}


LOAD = re.compile(r"^\s*(nft\s+-f|iptables-restore\s*<|ip6tables-restore\s*<)\s*(/\S+)")


def _drop_unwritten_loads(script: str) -> str:
    """Comment out 'nft -f /etc/x' / 'iptables-restore < /etc/x' when the answer never writes that
    file itself (the rules were shown as a block, which we already load directly)."""
    out = []
    for line in script.splitlines():
        m = LOAD.match(line)
        if m:
            path = m.group(2)
            written = re.search(rf"(>|\btee\b)\s*{re.escape(path)}\b", "\n".join(out))
            if not written:
                out.append("# [dropped: loads a file the answer never writes] " + line)
                continue
        out.append(line)
    return "\n".join(out)
