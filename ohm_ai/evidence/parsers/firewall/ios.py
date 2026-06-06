"""Cisco IOS + ASA ACL adapters -> ordered ``FirewallRuleIR`` (EVID-04).

Uses ``ciscoconfparse2.CiscoConfParse`` (IOS syntax) to walk the config hierarchically,
then deterministically tokenizes each ACE into the vendor-agnostic IR. ``rule_index`` is
assigned in strict source order — order is load-bearing for Phase 4 shadowing/precedence
analysis (02-RESEARCH Pitfall 2). The terminal synthesized implicit-deny is appended by the
caller (``ir.parse_firewall``), not here, so every dialect shares one synthesis path.

Each rule carries verbatim ``raw_text`` so the parse is auditable against the source.
"""

from __future__ import annotations

from ciscoconfparse2 import CiscoConfParse

from ohm_ai.evidence.model import FirewallRuleIR

# IOS/ASA ACE actions we recognize. Anything else is left for the caller to notice.
_ACTIONS = {"permit", "deny"}


def _parse_ace_tokens(
    action: str, tokens: list[str], vendor: str, rule_index: int, raw: str
) -> FirewallRuleIR:
    """Tokenize the body of an ACE (after the action word) into a FirewallRuleIR.

    Grammar handled (IOS/ASA extended ACE):
        <action> <protocol> <src-spec> [<src-port-op>] <dst-spec> [<dst-port-op>]
    where a spec is ``any`` | ``host <ip>`` | ``<ip> <wildcard-or-mask>`` and a port-op is
    ``eq|gt|lt|neq|range <port...>``. Parsing is positional + deterministic (no regex guessing).
    """
    protocol = tokens[0] if tokens else None
    rest = tokens[1:]

    def take_spec(idx: int) -> tuple[str | None, int]:
        """Consume an address spec starting at idx; return (spec_text, next_idx)."""
        if idx >= len(rest):
            return None, idx
        tok = rest[idx]
        if tok == "any":
            return "any", idx + 1
        if tok == "host" and idx + 1 < len(rest):
            return f"host {rest[idx + 1]}", idx + 2
        # bare <ip> <wildcard/mask>
        if idx + 1 < len(rest):
            return f"{tok} {rest[idx + 1]}", idx + 2
        return tok, idx + 1

    def take_port(idx: int) -> tuple[str | None, int]:
        """Consume an optional port operator starting at idx; return (port_text, next_idx)."""
        if idx >= len(rest):
            return None, idx
        op = rest[idx]
        if op in ("eq", "gt", "lt", "neq"):
            if idx + 1 < len(rest):
                return f"{op} {rest[idx + 1]}", idx + 2
            return op, idx + 1
        if op == "range" and idx + 2 < len(rest):
            return f"range {rest[idx + 1]} {rest[idx + 2]}", idx + 3
        return None, idx

    i = 0
    src, i = take_spec(i)
    src_port, i = take_port(i)
    dst, i = take_spec(i)
    dst_port, i = take_port(i)

    return FirewallRuleIR(
        rule_index=rule_index,
        vendor=vendor,
        action=action,  # type: ignore[arg-type]  # constrained to permit/deny upstream
        src=src,
        dst=dst,
        src_port=src_port,
        dst_port=dst_port,
        protocol=protocol,
        is_implicit=False,
        raw_text=raw,
    )


def _ace_line_to_rule(line: str, vendor: str, rule_index: int) -> FirewallRuleIR | None:
    """Parse a single ACE source line into a FirewallRuleIR, or None if not an ACE."""
    raw = line.strip()
    tokens = raw.split()
    if not tokens:
        return None
    # Strip a leading ASA `access-list <name> extended` preamble down to the action.
    if tokens[0] == "access-list":
        # access-list <name> extended <action> ...
        if "extended" in tokens:
            ext = tokens.index("extended")
            tokens = tokens[ext + 1 :]
        else:
            tokens = tokens[2:]
    if not tokens or tokens[0] not in _ACTIONS:
        return None
    action = tokens[0]
    return _parse_ace_tokens(action, tokens[1:], vendor, rule_index, raw)


def parse_ios(text: str) -> list[FirewallRuleIR]:
    """Parse Cisco IOS ``ip access-list`` blocks into ordered FirewallRuleIR."""
    parse = CiscoConfParse(text.splitlines(), syntax="ios")
    rules: list[FirewallRuleIR] = []
    for acl in parse.find_objects(r"^ip access-list"):
        for ace in acl.children:
            rule = _ace_line_to_rule(ace.text, "cisco-ios", len(rules))
            if rule is not None:
                rules.append(rule)
    return rules


def parse_asa(text: str) -> list[FirewallRuleIR]:
    """Parse Cisco ASA ``access-list ... extended`` ACEs into ordered FirewallRuleIR."""
    parse = CiscoConfParse(text.splitlines(), syntax="ios")
    rules: list[FirewallRuleIR] = []
    for line in parse.find_objects(r"^access-list\s+\S+\s+extended"):
        rule = _ace_line_to_rule(line.text, "cisco-asa", len(rules))
        if rule is not None:
            rules.append(rule)
    return rules
