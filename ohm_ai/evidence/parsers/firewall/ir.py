"""Firewall IR assembly + registry entrypoint (EVID-04).

This is the fail-loud spine for firewall/ACL evidence:

    read text -> detect_vendor (raises on unknown) -> dispatch to a dialect adapter
    -> assign contiguous rule_index in source order -> append a synthesized terminal
    implicit-deny (is_implicit=True) -> wrap each rule in an EvidenceItem with Provenance.

Two non-negotiable guarantees (02-RESEARCH Pitfall 1/2, threats T-02-03-01/02):
  * An unknown OR detected-but-unsupported dialect (e.g. FortiGate) raises
    ``UnknownDialectError`` — we NEVER return a partial or empty result.
  * Rule order is preserved (rule_index contiguous) and the default-deny is made explicit
    as a synthesized terminal rule, because both carry security meaning downstream.

The parser self-registers as ``firewall_config`` at import time via ``register_parser`` —
it never edits ``registry.py`` or ``ingest.py``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from ohm_ai.evidence.errors import UnknownDialectError
from ohm_ai.evidence.model import (
    EvidenceItem,
    FirewallRuleIR,
    Provenance,
    SourceSpan,
)
from ohm_ai.evidence.parsers.firewall.detect import detect_vendor
from ohm_ai.evidence.parsers.firewall.ios import parse_asa, parse_ios
from ohm_ai.evidence.parsers.firewall.junos import parse_junos
from ohm_ai.evidence.registry import register_parser

PARSER_NAME = "ciscoconfparse2-firewall"
PARSER_VERSION = "1"

# Detected-vendor -> adapter. A vendor detected but absent here (e.g. "fortigate") is a
# loud failure, NOT a silent empty parse.
ADAPTERS: dict[str, Callable[[str], list[FirewallRuleIR]]] = {
    "cisco-ios": parse_ios,
    "cisco-asa": parse_asa,
    "junos-brace": parse_junos,
}


def build_rules(text: str) -> list[FirewallRuleIR]:
    """Detect, dispatch, and synthesize the terminal implicit-deny. The pure-IR core.

    Raises ``UnknownDialectError`` when the dialect is unknown or unsupported in v1.
    """
    vendor = detect_vendor(text)  # raises UnknownDialectError on unknown
    if vendor not in ADAPTERS:
        # e.g. fortigate: detected, but ciscoconfparse2 cannot parse it and we have no
        # v1 adapter. Refuse to partial-parse (Pitfall 1).
        raise UnknownDialectError(
            f"Dialect {vendor!r} detected but not supported. Refusing to partial-parse."
        )

    rules = ADAPTERS[vendor](text)

    # Synthesized terminal implicit-deny — makes default-deny explicit in the IR so Phase 4
    # can reason about what is NOT permitted (Pitfall 2). Always last, always is_implicit.
    rules.append(
        FirewallRuleIR(
            rule_index=len(rules),
            vendor=vendor,
            action="deny",
            is_implicit=True,
            raw_text="<implicit deny-all>",
        )
    )
    return rules


def parse_firewall(path: Path, engagement_id: str) -> list[EvidenceItem]:
    """Registry entrypoint: parse a firewall config blob into stamped EvidenceItems.

    Reads the stored blob, builds the ordered IR (fail-loud on unknown dialect), and wraps
    each rule in an EvidenceItem carrying engagement_id + Provenance. A parse failure is NOT
    swallowed — it surfaces so a coverage hole is never hidden.
    """
    text = Path(path).read_text(encoding="utf-8")
    rules = build_rules(text)

    source_file_id = Path(path).name
    extracted_at = datetime.now(UTC)
    items: list[EvidenceItem] = []
    for rule in rules:
        # A stable, content-addressed id so re-ingest is idempotent per (engagement, rule).
        digest = hashlib.sha256(
            f"{engagement_id}:{source_file_id}:{rule.rule_index}:{rule.raw_text}".encode()
        ).hexdigest()[:16]
        provenance = Provenance(
            span=SourceSpan(source_file_id=source_file_id),
            parser=PARSER_NAME,
            parser_version=PARSER_VERSION,
            extraction_confidence=1.0,  # deterministic parse
            extracted_at=extracted_at,
        )
        items.append(
            EvidenceItem(
                id=f"fw-{digest}",
                engagement_id=engagement_id,
                evidence_type="firewall_config",
                payload=rule,
                provenance=provenance,
            )
        )
    return items


# Self-register at import time — the seam every Wave-1 slice plugs into (do not edit registry.py).
register_parser("firewall_config", parse_firewall)
