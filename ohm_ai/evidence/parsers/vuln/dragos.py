"""Best-effort Dragos JSON adapter (EVID-05).

schema unverified against a real export — harden when a real/sanitized sample arrives.

This adapter maps a DOCUMENTED Dragos Platform vulnerability JSON export schema (a top-level
``vulnerabilities`` array of objects with ``title``, ``severity``, ``cve`` (list), ``cvss``,
``ip``, ``port``, and an optional ``last_seen`` timestamp) into normalized ``VulnFinding``s
using the SINGLE shared ``normalize_severity`` table. ``last_seen`` (when present) is parsed
defensively with ``python-dateutil`` (Pitfall 6 — heterogeneous date strings) and preserved
in ``raw``; Dragos exports carry no Nessus-style plugin id, so ``plugin_id`` is ``None``.

It is shipped best-effort per the accepted mis-parse risk (Open Question 3 RESOLVED, user
decision 2026-06-05): the field names are from Dragos's documented export, NOT verified
against a real client export. When a real/sanitized sample arrives, update
``REQUIRED_FIELDS`` / the field constants and replace the golden fixture — no dispatch
changes needed.

Fail-loud: missing documented fields raise ``UnknownSchemaError`` naming the vendor — no
field guessing, no silent empty return.
"""

from __future__ import annotations

import json
from pathlib import Path

from dateutil import parser as date_parser

from ohm_ai.evidence.errors import UnknownSchemaError
from ohm_ai.evidence.model import EvidenceItem, VulnFinding
from ohm_ai.evidence.parsers.vuln._csv_common import (
    assert_size_cap,
    build_item,
    float_or_none,
    source_file_id_for,
    str_or_none,
)
from ohm_ai.evidence.parsers.vuln.severity import normalize_severity

# Accepted best-effort mis-parse risk: schema not validated against a real export.
SCHEMA_UNVERIFIED = True

PARSER_NAME = "dragos-json"
PARSER_VERSION = "02-04.1-best-effort"

# Documented Dragos vulnerability-export fields (see module docstring caveat).
KEY_VULNS = "vulnerabilities"
F_TITLE = "title"
F_SEVERITY = "severity"
F_CVE = "cve"
F_CVSS = "cvss"
F_IP = "ip"
F_PORT = "port"
F_LAST_SEEN = "last_seen"

REQUIRED_FIELDS: set[str] = {F_TITLE, F_SEVERITY, F_IP}


def _normalize_cve(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    return [text] if text else []


def _normalize_last_seen(value: object, raw: dict) -> None:
    """Defensively parse last_seen with python-dateutil; preserve ISO form in raw."""
    if value is None or str(value).strip() == "":
        return
    try:
        parsed = date_parser.parse(str(value))
        raw[f"{F_LAST_SEEN}_normalized"] = parsed.isoformat()
    except (ValueError, OverflowError):
        # keep the verbatim value in raw; don't fail the whole record on a bad date
        raw[f"{F_LAST_SEEN}_normalized"] = None


class DragosAdapter:
    """VulnAdapter for Dragos Platform JSON exports (best-effort, schema unverified)."""

    source_tool = "dragos"

    def can_handle(self, path: Path, head: bytes) -> bool:
        if path.suffix.lower() != ".json":
            return False
        return KEY_VULNS.encode() in head

    def parse(self, path: Path, engagement_id: str) -> list[EvidenceItem]:
        path = Path(path)
        assert_size_cap(path)
        try:
            doc = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            raise UnknownSchemaError(
                f"dragos: file is not valid JSON ({exc}); refusing to guess."
            ) from exc

        records = doc.get(KEY_VULNS) if isinstance(doc, dict) else None
        if not isinstance(records, list):
            raise UnknownSchemaError(
                f"dragos: export schema not recognized — expected a top-level "
                f"{KEY_VULNS!r} array (SCHEMA_UNVERIFIED best-effort adapter). "
                f"Refusing to guess. Supply a real/sanitized sample to harden."
            )

        source_file_id = source_file_id_for(path)
        items: list[EvidenceItem] = []
        for idx, record in enumerate(records):
            if not isinstance(record, dict):
                raise UnknownSchemaError(
                    f"dragos: record {idx} is not an object; schema not recognized."
                )
            missing = REQUIRED_FIELDS - set(record.keys())
            if missing:
                raise UnknownSchemaError(
                    f"dragos: record {idx} missing required fields {sorted(missing)} "
                    f"(present: {sorted(record.keys())}). Refusing to guess. "
                    f"SCHEMA_UNVERIFIED — supply a real/sanitized sample to harden."
                )
            raw = dict(record)
            _normalize_last_seen(record.get(F_LAST_SEEN), raw)
            finding = VulnFinding(
                plugin_id=None,  # Dragos exports carry no Nessus-style plugin id
                name=str(record.get(F_TITLE) or ""),
                severity=normalize_severity(record.get(F_SEVERITY)),
                cve=_normalize_cve(record.get(F_CVE)),
                cvss_base=float_or_none(record.get(F_CVSS)),
                host_ip=str_or_none(record.get(F_IP)),
                port=str_or_none(record.get(F_PORT)),
                source_tool="dragos",
                raw=raw,
            )
            items.append(
                build_item(
                    finding=finding,
                    engagement_id=engagement_id,
                    source_file_id=source_file_id,
                    parser=PARSER_NAME,
                    parser_version=PARSER_VERSION,
                    row=idx,
                )
            )
        return items
