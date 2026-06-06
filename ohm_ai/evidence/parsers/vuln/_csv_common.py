"""Shared helpers for the best-effort CSV/JSON vuln adapters.

Injection-safe by construction: ``pandas.read_csv`` is used with no eval-y options, cell
content is NEVER eval'd/exec'd or treated as a formula/path (threat T-02-04-04), and a
byte-size cap bounds oversized inputs before parse (threat T-02-04-02). The file path is
already content-addressed by 02-01 ingest (no client-controlled path).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ohm_ai.evidence.errors import UnknownSchemaError
from ohm_ai.evidence.model import (
    EvidenceItem,
    Provenance,
    SourceSpan,
    VulnFinding,
)

# Size cap for tabular/JSON exports (bounds OOM DoS before parse).
MAX_EXPORT_BYTES = 128 * 1024 * 1024  # 128 MiB


def source_file_id_for(path: Path) -> str:
    """02-01 ingest stores blobs sha256-addressed; the filename stem is the id. Fallback to
    the stem so adapters are directly testable against fixture paths."""
    return path.stem


def build_item(
    *,
    finding: VulnFinding,
    engagement_id: str,
    source_file_id: str,
    parser: str,
    parser_version: str,
    extracted_at: datetime | None = None,
    row: int | None = None,
    confidence: float = 1.0,
) -> EvidenceItem:
    """Wrap a VulnFinding in an EvidenceItem with Provenance + engagement scope."""
    provenance = Provenance(
        span=SourceSpan(source_file_id=source_file_id, row=row),
        parser=parser,
        parser_version=parser_version,
        extraction_confidence=confidence,
        extracted_at=extracted_at or datetime.now(UTC),
    )
    suffix = finding.plugin_id or finding.name
    evidence_id = f"{source_file_id}:{finding.host_ip or 'unknown'}:{suffix}"
    return EvidenceItem(
        id=evidence_id,
        engagement_id=engagement_id,
        evidence_type="vuln_scan",
        payload=finding,
        provenance=provenance,
    )


def assert_size_cap(path: Path) -> None:
    size = path.stat().st_size
    if size > MAX_EXPORT_BYTES:
        raise ValueError(
            f"export {path.name} is {size} bytes, exceeding the {MAX_EXPORT_BYTES}-byte "
            f"safety cap; refusing to parse (DoS guard)."
        )


def read_csv_safe(path: Path) -> pd.DataFrame:
    """Read a CSV with no eval-y options. Everything is read as string (no type inference
    that could coerce/lose data); cell content is never interpreted as code or a formula."""
    assert_size_cap(path)
    # dtype=str => no numeric/date coercion; keep_default_na=False => empty cells are "".
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False)


def assert_columns(vendor: str, df: pd.DataFrame, required: set[str]) -> None:
    """Fail loud (UnknownSchemaError naming the vendor) when documented columns are absent.

    Never guess columns. Never return [] silently.
    """
    present = set(df.columns)
    missing = required - present
    if missing:
        raise UnknownSchemaError(
            f"{vendor}: export schema not recognized — missing required columns "
            f"{sorted(missing)} (present: {sorted(present)}). "
            f"Refusing to guess column meanings. This is a best-effort adapter built from a "
            f"documented schema (SCHEMA_UNVERIFIED); supply a real/sanitized sample to harden."
        )


def split_cves(value: str | None) -> list[str]:
    """Split a CVE cell that may hold a comma/space/semicolon-separated list."""
    if not value:
        return []
    parts = [p.strip() for p in value.replace(";", ",").replace(" ", ",").split(",")]
    return [p for p in parts if p]


def float_or_none(value: object) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def str_or_none(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
