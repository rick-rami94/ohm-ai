"""EVID-04 firewall/ACL parser tests — golden round-trips + fail-loud negatives.

Two security-load-bearing guarantees are asserted here:
  1. Rule order is preserved (rule_index contiguous in source order) and every parsed ACL
     ends with a synthesized terminal implicit-deny (is_implicit=True).
  2. FortiGate and any unknown/garbage dialect raise UnknownDialectError — NEVER a partial
     or empty parse (02-RESEARCH Pitfall 1/2).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ohm_ai.evidence.errors import UnknownDialectError
from ohm_ai.evidence.model import EvidenceItem, FirewallRuleIR
from ohm_ai.evidence.parsers.firewall import build_rules, detect_vendor, parse_firewall
from ohm_ai.evidence.registry import get_parser, is_registered

FIXTURES = Path(__file__).parent / "fixtures" / "firewall"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


# ---- golden IOS round-trip --------------------------------------------------------------
def test_ios_golden_matches_expected() -> None:
    """Parsed IOS IR equals the golden expected_ios.json, payload-for-payload."""
    rules = build_rules(_read("ios_acl.txt"))
    actual = [json.loads(r.model_dump_json()) for r in rules]
    expected = json.loads((FIXTURES / "expected_ios.json").read_text(encoding="utf-8"))
    assert actual == expected


def test_ios_rule_index_contiguous_in_source_order() -> None:
    """rule_index is 0..N-1 contiguous, in source order (order is load-bearing)."""
    rules = build_rules(_read("ios_acl.txt"))
    assert [r.rule_index for r in rules] == list(range(len(rules)))


def test_ios_detected_as_cisco_ios() -> None:
    assert detect_vendor(_read("ios_acl.txt")) == "cisco-ios"


# ---- implicit-deny synthesis (all supported dialects) -----------------------------------
@pytest.mark.parametrize("fixture", ["ios_acl.txt", "asa_acl.txt", "junos.conf"])
def test_terminal_rule_is_synthesized_implicit_deny(fixture: str) -> None:
    """The last emitted rule is the synthesized implicit-deny (is_implicit=True, deny)."""
    rules = build_rules(_read(fixture))
    last = rules[-1]
    assert last.is_implicit is True
    assert last.action in {"deny", "drop"}
    assert last.raw_text == "<implicit deny-all>"
    # exactly one implicit rule, and it is terminal
    assert sum(1 for r in rules if r.is_implicit) == 1


# ---- ASA --------------------------------------------------------------------------------
def test_asa_detected_and_parsed_ordered() -> None:
    assert detect_vendor(_read("asa_acl.txt")) == "cisco-asa"
    rules = build_rules(_read("asa_acl.txt"))
    real = [r for r in rules if not r.is_implicit]
    assert len(real) == 5  # five explicit ACEs
    assert [r.rule_index for r in rules] == list(range(len(rules)))
    assert all(r.vendor == "cisco-asa" for r in rules)


# ---- Junos (brace dialect via ciscoconfparse2 syntax=) ----------------------------------
def test_junos_detected_as_brace() -> None:
    assert detect_vendor(_read("junos.conf")) == "junos-brace"


def test_junos_parsed_via_brace_adapter() -> None:
    rules = build_rules(_read("junos.conf"))
    real = [r for r in rules if not r.is_implicit]
    assert len(real) == 3  # three policies
    assert [r.action for r in real] == ["permit", "permit", "deny"]
    # zones carried from the from-zone/to-zone header
    assert real[0].src_zone == "trust"
    assert real[0].dst_zone == "untrust"
    assert [r.rule_index for r in rules] == list(range(len(rules)))


# ---- FAIL LOUD: FortiGate + garbage -----------------------------------------------------
def test_fail_loud() -> None:
    """FortiGate (detected, unsupported) AND garbage (no signature) both raise — never empty."""
    # FortiGate: detected but no v1 adapter -> raises, does not return a partial list.
    with pytest.raises(UnknownDialectError):
        build_rules(_read("fortigate.conf"))
    # Garbage: no signature claims it -> raises.
    with pytest.raises(UnknownDialectError):
        build_rules(_read("garbage.txt"))


def test_fortigate_is_detected_but_unsupported() -> None:
    """detect_vendor recognizes fortigate; dispatch then refuses to partial-parse it."""
    assert detect_vendor(_read("fortigate.conf")) == "fortigate"


def test_garbage_detection_raises() -> None:
    with pytest.raises(UnknownDialectError):
        detect_vendor(_read("garbage.txt"))


# ---- registry self-registration ---------------------------------------------------------
def test_parser_self_registered() -> None:
    """Importing the package registers `firewall_config` (no edit to registry.py)."""
    assert is_registered("firewall_config")
    assert get_parser("firewall_config") is parse_firewall


# ---- registry entrypoint produces stamped EvidenceItems ---------------------------------
def test_parse_firewall_entrypoint_stamps_evidence_items() -> None:
    """parse_firewall(path, engagement_id) returns EvidenceItems with provenance + engagement."""
    items = parse_firewall(FIXTURES / "ios_acl.txt", "eng-123")
    assert items, "expected non-empty EvidenceItems"
    assert all(isinstance(it, EvidenceItem) for it in items)
    assert all(it.engagement_id == "eng-123" for it in items)
    assert all(it.evidence_type == "firewall_config" for it in items)
    assert all(isinstance(it.payload, FirewallRuleIR) for it in items)
    # provenance is stamped with the deterministic parser + non-empty version
    assert all(it.provenance.parser_version for it in items)
    assert all(it.provenance.extraction_confidence == 1.0 for it in items)
    # terminal item is the implicit-deny
    assert items[-1].payload.is_implicit is True


def test_fail_loud_through_entrypoint() -> None:
    """The registry entrypoint also fails loud on FortiGate (no empty-list fallback)."""
    with pytest.raises(UnknownDialectError):
        parse_firewall(FIXTURES / "fortigate.conf", "eng-123")
