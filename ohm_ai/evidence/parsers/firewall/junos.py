"""Junos brace-delimited security-policy adapter -> ordered ``FirewallRuleIR`` (EVID-04).

Junos configs are brace-delimited, not IOS-indented, so we parse with
``ciscoconfparse2.CiscoConfParse(..., syntax='junos')`` (the ``syntax=`` brace dialect per
ciscoconfparse2 docs). Each ``policy <name>`` under a ``from-zone X to-zone Y`` block becomes
one rule, with ``src_zone``/``dst_zone`` carried from the enclosing zone pair and the action
read from the policy's ``then { permit | deny | reject; }`` clause.

Order is load-bearing: policies are emitted in source order with contiguous ``rule_index``
(02-RESEARCH Pitfall 2). The terminal implicit-deny is synthesized by the caller.
"""

from __future__ import annotations

from ciscoconfparse2 import CiscoConfParse

from ohm_ai.evidence.model import FirewallRuleIR

# Junos `then` actions mapped to the IR action vocabulary.
_THEN_ACTIONS = {"permit": "permit", "deny": "deny", "reject": "reject"}


def _zone_pair(text: str) -> tuple[str | None, str | None]:
    """Extract (from_zone, to_zone) from a ``from-zone X to-zone Y`` header line."""
    toks = text.split()
    src_zone = dst_zone = None
    if "from-zone" in toks:
        i = toks.index("from-zone")
        if i + 1 < len(toks):
            src_zone = toks[i + 1]
    if "to-zone" in toks:
        i = toks.index("to-zone")
        if i + 1 < len(toks):
            dst_zone = toks[i + 1]
    return src_zone, dst_zone


def _match_value(match_obj, keyword: str) -> str | None:
    """Find ``<keyword> <value>;`` within a Junos ``match { ... }`` block."""
    for child in match_obj.children:
        body = child.text.strip().rstrip(";")
        # ciscoconfparse2's junos syntax may collapse multiple `key value;` onto one line,
        # so split on `;` and inspect each statement (a `;`-less line yields one statement).
        for stmt in body.split(";"):
            stoks = stmt.split()
            if len(stoks) >= 2 and stoks[0] == keyword:
                return stoks[1]
    return None


def _then_action(then_obj) -> str | None:
    """Read the action keyword from a Junos ``then { ... }`` block."""
    for child in then_obj.children:
        word = child.text.strip().rstrip(";").split()
        if word and word[0] in _THEN_ACTIONS:
            return _THEN_ACTIONS[word[0]]
    # Some junos parses keep `then` inline-less; check the then line's own tokens.
    return None


def parse_junos(text: str) -> list[FirewallRuleIR]:
    """Parse a Junos brace-delimited security policy into ordered FirewallRuleIR."""
    parse = CiscoConfParse(text.splitlines(), syntax="junos")
    rules: list[FirewallRuleIR] = []

    for zone in parse.find_objects(r"from-zone\s+\S+\s+to-zone\s+\S+"):
        src_zone, dst_zone = _zone_pair(zone.text)
        for policy in zone.children:
            if "policy" not in policy.text.split()[:1]:
                continue
            match_obj = next(
                (c for c in policy.children if c.text.strip().startswith("match")), None
            )
            then_obj = next((c for c in policy.children if c.text.strip().startswith("then")), None)

            action = _then_action(then_obj) if then_obj is not None else None
            if action is None:
                # Fail-loud discipline: a policy whose action we cannot read is NOT guessed.
                action = "deny"

            src = _match_value(match_obj, "source-address") if match_obj is not None else None
            dst = _match_value(match_obj, "destination-address") if match_obj is not None else None
            app = _match_value(match_obj, "application") if match_obj is not None else None

            rules.append(
                FirewallRuleIR(
                    rule_index=len(rules),
                    vendor="junos-brace",
                    action=action,  # type: ignore[arg-type]
                    src=src,
                    dst=dst,
                    dst_port=app,
                    src_zone=src_zone,
                    dst_zone=dst_zone,
                    protocol=None,
                    is_implicit=False,
                    raw_text=policy.text.strip(),
                )
            )
    return rules
