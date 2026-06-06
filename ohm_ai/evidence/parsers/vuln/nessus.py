"""Fully-proven Nessus v2 ``.nessus`` parser (EVID-05) — XXE/billion-laughs safe.

Nessus exports are XML: ``NessusClientData_v2 -> Report -> ReportHost -> ReportItem`` with
``pluginID`` / ``pluginName`` / ``severity`` / ``cvss_base_score`` / ``cve`` and a
``HostProperties`` ``host-ip`` tag (Nessus v2 file format,
https://docs.tenable.com/quick-reference/nessus-file-format/, verified 2026-06-05).

SECURITY-CRITICAL (Pitfall 4 / ASVS V5 / threats T-02-04-01, T-02-04-02): client XML is
untrusted. We parse ONLY through ``defusedxml.lxml.parse``, which forbids DTDs, external
entities, and entity expansion — so XXE (``file:///etc/passwd``) and billion-laughs bombs
raise instead of being resolved/expanded. Never use stdlib ``xml.etree`` or bare
``lxml.etree.parse`` on this input. A byte-size cap bounds expansion/OOM DoS before parse.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from defusedxml.lxml import parse as safe_parse

from ohm_ai.evidence.model import (
    EvidenceItem,
    Provenance,
    SourceSpan,
    VulnFinding,
)
from ohm_ai.evidence.parsers.vuln.severity import normalize_severity

PARSER_NAME = "lxml-nessus-v2"
PARSER_VERSION = "02-04.1"

# Resource cap: bound expansion/OOM DoS by refusing oversized inputs before parse.
# Real Nessus exports for a single engagement are comfortably under this ceiling.
MAX_NESSUS_BYTES = 256 * 1024 * 1024  # 256 MiB


def _float_or_none(value: str | None) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _source_file_id(path: Path) -> str:
    """Derive the content-addressed source_file_id from the stored blob path.

    02-01 ingest stores blobs sha256-addressed; the blob filename is the id. We fall back to
    the file stem so this parser is also directly testable against a fixture path.
    """
    return path.stem


def parse_nessus(path: str | Path, engagement_id: str) -> list[EvidenceItem]:
    """Parse a Nessus v2 ``.nessus`` file into normalized ``EvidenceItem``s.

    Each ReportItem becomes one ``VulnFinding`` (source_tool="nessus") with normalized
    severity and a verbatim ``raw`` record, wrapped in an ``EvidenceItem`` stamped with
    ``engagement_id`` + ``Provenance``. Raises a defusedxml exception on XXE/bomb input.
    """
    path = Path(path)

    size = path.stat().st_size
    if size > MAX_NESSUS_BYTES:
        raise ValueError(
            f"Nessus file {path.name} is {size} bytes, exceeding the "
            f"{MAX_NESSUS_BYTES}-byte safety cap; refusing to parse (DoS guard)."
        )

    # defusedxml.lxml.parse forbids DTDs/external entities/entity expansion -> XXE/bomb safe.
    tree = safe_parse(str(path))
    root = tree.getroot()

    source_file_id = _source_file_id(path)
    extracted_at = datetime.now(UTC)
    items: list[EvidenceItem] = []

    for host in root.iterfind(".//ReportHost"):
        host_ip = host.findtext("./HostProperties/tag[@name='host-ip']")
        for index, item in enumerate(host.iterfind("./ReportItem")):
            plugin_id = item.get("pluginID")
            name = item.get("pluginName") or ""
            raw_severity = item.findtext("severity")
            if raw_severity is None:
                raw_severity = item.get("severity")
            cves = [e.text for e in item.iterfind("cve") if e.text]
            cvss_base = _float_or_none(item.findtext("cvss_base_score"))
            port = item.get("port")

            # verbatim record for audit (no transformation beyond text extraction)
            raw = {
                "pluginID": plugin_id,
                "pluginName": name,
                "severity": raw_severity,
                "cvss_base_score": item.findtext("cvss_base_score"),
                "cve": cves,
                "port": port,
                "svc_name": item.get("svc_name"),
                "protocol": item.get("protocol"),
                "host_ip": host_ip,
                "description": item.findtext("description"),
            }

            finding = VulnFinding(
                plugin_id=plugin_id,
                name=name,
                severity=normalize_severity(raw_severity),
                cve=cves,
                cvss_base=cvss_base,
                host_ip=host_ip,
                port=port,
                source_tool="nessus",
                raw=raw,
            )
            provenance = Provenance(
                span=SourceSpan(source_file_id=source_file_id),
                parser=PARSER_NAME,
                parser_version=PARSER_VERSION,
                extraction_confidence=1.0,
                extracted_at=extracted_at,
            )
            evidence_id = f"{source_file_id}:{host_ip or 'unknown'}:{plugin_id or index}"
            items.append(
                EvidenceItem(
                    id=evidence_id,
                    engagement_id=engagement_id,
                    evidence_type="vuln_scan",
                    payload=finding,
                    provenance=provenance,
                )
            )

    return items
