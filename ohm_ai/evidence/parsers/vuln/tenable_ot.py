"""Best-effort Tenable.ot CSV adapter (EVID-05).

schema unverified against a real export — harden when a real/sanitized sample arrives.

This adapter maps a DOCUMENTED Tenable.ot/Tenable vulnerability CSV export schema
(``Plugin ID``, ``Name``, ``Severity``, ``CVE``, ``CVSS V3 Base Score``, ``IP Address``,
``Port``) into normalized ``VulnFinding``s using the SINGLE shared ``normalize_severity``
table. It is shipped best-effort per the accepted mis-parse risk (Open Question 3 RESOLVED,
user decision 2026-06-05 "Best-effort all four now"): the column names are taken from
Tenable's published export documentation, NOT verified against a real client export. When a
real/sanitized sample arrives, update ``REQUIRED_COLUMNS`` / ``_COLUMN_MAP`` and replace the
golden fixture — no changes to dispatch are needed.

Fail-loud: if the documented columns are absent it raises ``UnknownSchemaError`` naming the
vendor — it never guesses columns and never returns ``[]`` silently.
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

PARSER_NAME = "pandas-tenable-ot-csv"
PARSER_VERSION = "02-04.1-best-effort"

# Documented Tenable.ot vulnerability-export columns (see module docstring caveat).
COL_PLUGIN_ID = "Plugin ID"
COL_NAME = "Name"
COL_SEVERITY = "Severity"
COL_CVE = "CVE"
COL_CVSS = "CVSS V3 Base Score"
COL_IP = "IP Address"
COL_PORT = "Port"

REQUIRED_COLUMNS: set[str] = {COL_PLUGIN_ID, COL_NAME, COL_SEVERITY, COL_IP}


class TenableOtAdapter:
    """VulnAdapter for Tenable.ot CSV exports (best-effort, schema unverified)."""

    source_tool = "tenable_ot"

    def can_handle(self, path: Path, head: bytes) -> bool:
        if path.suffix.lower() != ".csv":
            return False
        first_line = head.split(b"\n", 1)[0]
        return COL_PLUGIN_ID.encode() in first_line and COL_CVSS.encode() in first_line

    def parse(self, path: Path, engagement_id: str) -> list[EvidenceItem]:
        path = Path(path)
        df = read_csv_safe(path)
        assert_columns("tenable_ot", df, REQUIRED_COLUMNS)

        source_file_id = source_file_id_for(path)
        items: list[EvidenceItem] = []
        for idx, record in enumerate(df.to_dict(orient="records")):
            finding = VulnFinding(
                plugin_id=str_or_none(record.get(COL_PLUGIN_ID)),
                name=str(record.get(COL_NAME) or ""),
                severity=normalize_severity(record.get(COL_SEVERITY)),
                cve=split_cves(record.get(COL_CVE)),
                cvss_base=float_or_none(record.get(COL_CVSS)),
                host_ip=str_or_none(record.get(COL_IP)),
                port=str_or_none(record.get(COL_PORT)),
                source_tool="tenable_ot",
                raw={k: ("" if v is None else str(v)) for k, v in record.items()},
            )
            items.append(
                build_item(
                    finding=finding,
                    engagement_id=engagement_id,
                    source_file_id=source_file_id,
                    parser=PARSER_NAME,
                    parser_version=PARSER_VERSION,
                    row=idx + 2,  # 1-based, +1 for header row
                )
            )
        return items
