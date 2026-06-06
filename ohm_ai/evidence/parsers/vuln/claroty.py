"""Best-effort Claroty CTD CSV adapter (EVID-05).

schema unverified against a real export — harden when a real/sanitized sample arrives.

This adapter maps a DOCUMENTED Claroty (CTD) vulnerability CSV export schema
(``Insight Name``, ``Severity``, ``CVE ID``, ``CVSS Score``, ``IP Address``, ``Port``) into
normalized ``VulnFinding``s using the SINGLE shared ``normalize_severity`` table. Claroty
exports do not carry a Nessus-style numeric plugin id, so ``plugin_id`` is left ``None``.

It is shipped best-effort per the accepted mis-parse risk (Open Question 3 RESOLVED, user
decision 2026-06-05): the column names are from Claroty's documented export, NOT verified
against a real client export. When a real/sanitized sample arrives, update
``REQUIRED_COLUMNS`` / the column constants and replace the golden fixture — no dispatch
changes needed.

Fail-loud: missing documented columns raise ``UnknownSchemaError`` naming the vendor — no
column guessing, no silent empty return.
"""

from __future__ import annotations

from pathlib import Path

from ohm_ai.evidence.model import EvidenceItem, VulnFinding
from ohm_ai.evidence.parsers.vuln._csv_common import (
    assert_columns,
    build_item,
    float_or_none,
    read_csv_safe,
    source_file_id_for,
    split_cves,
    str_or_none,
)
from ohm_ai.evidence.parsers.vuln.severity import normalize_severity

# Accepted best-effort mis-parse risk: schema not validated against a real export.
SCHEMA_UNVERIFIED = True

PARSER_NAME = "pandas-claroty-csv"
PARSER_VERSION = "02-04.1-best-effort"

# Documented Claroty CTD vulnerability-export columns (see module docstring caveat).
COL_NAME = "Insight Name"
COL_SEVERITY = "Severity"
COL_CVE = "CVE ID"
COL_CVSS = "CVSS Score"
COL_IP = "IP Address"
COL_PORT = "Port"

REQUIRED_COLUMNS: set[str] = {COL_NAME, COL_SEVERITY, COL_CVE, COL_IP}


class ClarotyAdapter:
    """VulnAdapter for Claroty CTD CSV exports (best-effort, schema unverified)."""

    source_tool = "claroty"

    def can_handle(self, path: Path, head: bytes) -> bool:
        if path.suffix.lower() != ".csv":
            return False
        first_line = head.split(b"\n", 1)[0]
        return COL_NAME.encode() in first_line and COL_CVE.encode() in first_line

    def parse(self, path: Path, engagement_id: str) -> list[EvidenceItem]:
        path = Path(path)
        df = read_csv_safe(path)
        assert_columns("claroty", df, REQUIRED_COLUMNS)

        source_file_id = source_file_id_for(path)
        items: list[EvidenceItem] = []
        for idx, record in enumerate(df.to_dict(orient="records")):
            finding = VulnFinding(
                plugin_id=None,  # Claroty exports carry no Nessus-style plugin id
                name=str(record.get(COL_NAME) or ""),
                severity=normalize_severity(record.get(COL_SEVERITY)),
                cve=split_cves(record.get(COL_CVE)),
                cvss_base=float_or_none(record.get(COL_CVSS)),
                host_ip=str_or_none(record.get(COL_IP)),
                port=str_or_none(record.get(COL_PORT)),
                source_tool="claroty",
                raw={k: ("" if v is None else str(v)) for k, v in record.items()},
            )
            items.append(
                build_item(
                    finding=finding,
                    engagement_id=engagement_id,
                    source_file_id=source_file_id,
                    parser=PARSER_NAME,
                    parser_version=PARSER_VERSION,
                    row=idx + 2,
                )
            )
        return items
