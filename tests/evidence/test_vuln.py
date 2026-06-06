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
from ohm_ai.evidence.parsers.vuln.dispatch import parse_vuln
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


# ---- dispatch: format-detect routing for all four vendors ----
def test_dispatch_routes_nessus():
    items = parse_vuln(FIXTURES / "sample.nessus", ENGAGEMENT)
    got = [_comparable(f) for f in _findings(items)]
    assert got == _load_expected("expected_nessus.json")


@pytest.mark.parametrize(
    "fixture,expected_file",
    [
        ("tenable_ot.csv", "expected_tenable_ot.json"),
        ("claroty.csv", "expected_claroty.json"),
        ("dragos.json", "expected_dragos.json"),
    ],
)
def test_dispatch_golden_roundtrip(fixture, expected_file):
    items = parse_vuln(FIXTURES / fixture, ENGAGEMENT)
    got = [_comparable(f) for f in _findings(items)]
    assert got == _load_expected(expected_file)


def test_dispatch_stamps_provenance_and_engagement():
    for fixture in ("tenable_ot.csv", "claroty.csv", "dragos.json"):
        items = parse_vuln(FIXTURES / fixture, ENGAGEMENT)
        assert items
        for item in items:
            assert item.engagement_id == ENGAGEMENT
            assert item.evidence_type == "vuln_scan"
            assert item.provenance.parser_version
            assert item.provenance.span.source_file_id
            assert isinstance(item.payload, VulnFinding)
            assert item.payload.raw  # verbatim record preserved


# ---- fail loud on unknown schema (no guessing, no silent empty return) ----
def test_dispatch_unknown_schema_fails_loud():
    with pytest.raises(UnknownSchemaError):
        parse_vuln(FIXTURES / "unknown.csv", ENGAGEMENT)


# ---- each non-Nessus adapter names the vendor when its documented columns are absent ----
@pytest.mark.parametrize(
    "module_name,vendor",
    [
        ("tenable_ot", "tenable_ot"),
        ("claroty", "claroty"),
        ("dragos", "dragos"),
    ],
)
def test_non_nessus_adapter_has_unverified_caveat(module_name, vendor):
    import importlib

    mod = importlib.import_module(f"ohm_ai.evidence.parsers.vuln.{module_name}")
    # discoverable caveat: module constant SCHEMA_UNVERIFIED + docstring marker
    assert getattr(mod, "SCHEMA_UNVERIFIED", False) is True
    assert "schema unverified" in (mod.__doc__ or "").lower()


def test_tenable_ot_missing_columns_names_vendor():
    from ohm_ai.evidence.parsers.vuln.tenable_ot import TenableOtAdapter

    adapter = TenableOtAdapter()
    # a CSV whose columns don't match Tenable.ot's documented schema -> fail loud, name vendor
    with pytest.raises(UnknownSchemaError) as exc:
        adapter.parse(FIXTURES / "unknown.csv", ENGAGEMENT)
    assert "tenable_ot" in str(exc.value).lower()


# ---- self-registration into the 02-01 registry ----
def test_vuln_parser_self_registers():
    import importlib

    from ohm_ai.evidence import registry
    from ohm_ai.evidence.parsers.vuln import dispatch

    registry.clear_registry()
    assert not registry.is_registered("vuln_scan")
    # (re-)importing the dispatch module self-registers vuln_scan -> parse_vuln.
    # reload forces re-execution even if the module was imported earlier this session.
    importlib.reload(dispatch)
    assert registry.is_registered("vuln_scan")
    parser = registry.get_parser("vuln_scan")
    items = parser(FIXTURES / "sample.nessus", ENGAGEMENT)
    assert items and all(isinstance(i.payload, VulnFinding) for i in items)


# ---- all four adapters share the SINGLE severity table (no per-vendor table) ----
def test_single_shared_severity_table():
    import ohm_ai.evidence.parsers.vuln.severity as sev

    # the package must expose exactly one normalize_severity; vendor modules import it
    from ohm_ai.evidence.parsers.vuln import claroty, dragos, nessus, tenable_ot

    for mod in (nessus, tenable_ot, claroty, dragos):
        assert mod.normalize_severity is sev.normalize_severity
