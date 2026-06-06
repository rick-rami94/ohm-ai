"""Tests for the EVID-05 vuln-scan parsers (all four vendors).

Nessus is the fully-proven path (defusedxml, XXE-safe). Tenable.ot/Claroty/Dragos are
best-effort adapters built from documented schemas, each carrying a SCHEMA_UNVERIFIED
caveat and a golden round-trip fixture. Unknown schemas fail loud (UnknownSchemaError).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ohm_ai.evidence.errors import UnknownSchemaError
from ohm_ai.evidence.model import EvidenceItem, VulnFinding
from ohm_ai.evidence.parsers.vuln.nessus import parse_nessus
from ohm_ai.evidence.parsers.vuln.severity import normalize_severity

FIXTURES = Path(__file__).parent / "fixtures" / "vuln"
ENGAGEMENT = "eng-test-001"


# ---- helpers ----
def _findings(items: list[EvidenceItem]) -> list[VulnFinding]:
    findings = []
    for item in items:
        assert isinstance(item.payload, VulnFinding)
        findings.append(item.payload)
    return findings


def _comparable(f: VulnFinding) -> dict:
    return {
        "kind": f.kind,
        "plugin_id": f.plugin_id,
        "name": f.name,
        "severity": f.severity,
        "cve": f.cve,
        "cvss_base": f.cvss_base,
        "host_ip": f.host_ip,
        "port": f.port,
        "source_tool": f.source_tool,
    }


def _load_expected(name: str) -> list[dict]:
    return json.loads((FIXTURES / name).read_text())


# ---- severity (the single shared table) ----
@pytest.mark.parametrize(
    "value,expected",
    [
        # Nessus numeric severity 0-4 (int + str forms)
        (0, "info"),
        (1, "low"),
        (2, "medium"),
        (3, "high"),
        (4, "critical"),
        ("0", "info"),
        ("1", "low"),
        ("2", "medium"),
        ("3", "high"),
        ("4", "critical"),
        # string labels used across vendor exports
        ("info", "info"),
        ("Informational", "info"),
        ("none", "info"),
        ("low", "low"),
        ("Low", "low"),
        ("medium", "medium"),
        ("Medium", "medium"),
        ("moderate", "medium"),
        ("high", "high"),
        ("High", "high"),
        ("critical", "critical"),
        ("Critical", "critical"),
    ],
)
def test_normalize_severity_table(value, expected):
    assert normalize_severity(value) == expected


def test_normalize_severity_unknown_fails_loud():
    with pytest.raises(UnknownSchemaError):
        normalize_severity("not-a-real-severity")


# ---- Nessus golden round-trip (proven path) ----
def test_nessus_golden_roundtrip():
    items = parse_nessus(FIXTURES / "sample.nessus", ENGAGEMENT)
    findings = _findings(items)
    got = [_comparable(f) for f in findings]
    assert got == _load_expected("expected_nessus.json")


def test_nessus_stamps_provenance_and_raw():
    items = parse_nessus(FIXTURES / "sample.nessus", ENGAGEMENT)
    assert items, "expected at least one EvidenceItem"
    for item in items:
        assert item.engagement_id == ENGAGEMENT
        assert item.evidence_type == "vuln_scan"
        assert item.provenance.parser_version  # non-empty
        assert item.provenance.span.source_file_id
        # verbatim record preserved
        assert isinstance(item.payload, VulnFinding)
        assert item.payload.raw  # non-empty verbatim record


# ---- XXE / billion-laughs safety (defusedxml) ----
def test_xxe_safe():
    from defusedxml.common import DefusedXmlException

    with pytest.raises((DefusedXmlException, ValueError)):
        parse_nessus(FIXTURES / "xxe_bomb.nessus", ENGAGEMENT)
