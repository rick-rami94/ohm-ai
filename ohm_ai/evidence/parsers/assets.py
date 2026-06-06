"""EVID-02 asset-inventory parser + EVID-10 column-mapping correction.

Asset inventories have no enforced schema (02-RESEARCH Pitfall 8 / Anti-Patterns: never
silently guess a column). This slice:

1. Reads CSV/XLSX into a pandas DataFrame, treating every cell as an opaque string
   (threat T-02-02 — no eval-y read options, no converters on untrusted input).
2. Auto-*proposes* a ``ColumnMapping`` (fuzzy header match) and surfaces every header it
   could not map in ``unmapped_columns`` so nothing is silently dropped
   (threat T-02-03 / EVID-10).
3. Normalizes each row into an ``Asset`` ``EvidenceItem`` stamped with a ``Provenance``
   ``SourceSpan`` carrying its 1-based source row, and preserves the verbatim row in
   ``raw_row`` for audit/re-decode.
4. Lets an assessor remap columns and re-normalize from the preserved ``raw_row``
   (``apply_mapping`` is registered as the ``review.set_column_mapping`` re-normalization
   hook → ``review_status = corrected``).

The frozen 02-01 contract (``model``/``registry``/``review``) is consumed, never modified;
this slice self-registers via ``register_parser("asset_inventory", parse_assets)`` and
``register_remap_hook(apply_mapping)`` at import time.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ohm_ai.evidence.errors import UnknownSchemaError
from ohm_ai.evidence.model import (
    Asset,
    EvidenceItem,
    Provenance,
    SourceSpan,
)
from ohm_ai.evidence.registry import register_parser
from ohm_ai.evidence.review import (
    ColumnMapping,
    register_remap_hook,
)

# Parser identity stamped into Provenance (reproducibility — 02-01 contract).
PARSER_ID = "pandas-openpyxl-assets"
PARSER_VERSION = f"pandas-{pd.__version__}"

# Header is source row 1 (1-based); the first data row is therefore row 2.
_HEADER_ROW_OFFSET = 2

_XLSX_SUFFIXES = (".xlsx", ".xlsm")

# Synonyms used to fuzzy-match messy OT headers onto the five ColumnMapping fields.
# Only fields that exist on ColumnMapping (the frozen EVID-10 contract) are mappable;
# any header not matched here is surfaced as an unmapped column (never silently dropped).
_FIELD_SYNONYMS: dict[str, tuple[str, ...]] = {
    "name": ("name", "device name", "hostname", "host name", "device", "asset", "asset name"),
    "ip": ("ip", "ip addr", "ip address", "address", "ipaddress", "ip_addr"),
    "asset_type": ("type", "asset type", "device type", "category", "class"),
    "zone": ("zone", "security zone", "area", "cell"),
    "criticality": ("crit", "criticality", "critical", "importance", "priority"),
}

# Field application order is deterministic so re-normalization is reproducible.
_MAPPABLE_FIELDS: tuple[str, ...] = ("name", "ip", "asset_type", "zone", "criticality")


def _normalize_header(header: str) -> str:
    return " ".join(str(header).strip().lower().replace("_", " ").split())


def propose_mapping(headers: list[str]) -> ColumnMapping:
    """Fuzzy-match source headers onto Asset fields; surface every unmapped header.

    A header is mapped to the first ``ColumnMapping`` field whose synonym set it matches.
    Headers that match no field are returned in ``unmapped_columns`` so the assessor can
    confirm or remap before the normalized data is trusted (EVID-10; never silently drop).
    """
    assignment: dict[str, str] = {}
    used: set[str] = set()
    for header in headers:
        norm = _normalize_header(header)
        for field in _MAPPABLE_FIELDS:
            if field in assignment:
                continue  # first header wins for a field (deterministic)
            if norm in _FIELD_SYNONYMS[field]:
                assignment[field] = header
                used.add(header)
                break
    unmapped = [h for h in headers if h not in used]
    return ColumnMapping(
        name=assignment.get("name"),
        ip=assignment.get("ip"),
        asset_type=assignment.get("asset_type"),
        zone=assignment.get("zone"),
        criticality=assignment.get("criticality"),
        unmapped_columns=unmapped,
    )


def _read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV with BOM-aware UTF-8, falling back to latin-1 (Pitfall 6: encoding chaos).

    All cells are read as opaque strings (``dtype=str``); empty cells become "" rather than
    NaN so ``raw_row`` is a faithful ``dict[str, str]``. No converters/engine tricks are
    passed on untrusted input (threat T-02-02).
    """
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=encoding)
        except UnicodeDecodeError:
            continue
    # last resort: replace undecodable bytes rather than crash, keeping raw fidelity best-effort
    return pd.read_csv(
        path, dtype=str, keep_default_na=False, encoding="utf-8", encoding_errors="replace"
    )


def _read_xlsx(path: Path) -> pd.DataFrame:
    """Read the first sheet of an XLSX via the openpyxl engine, cells as opaque strings.

    ``read_only`` workbook access bounds memory on large/hostile workbooks (threat T-02-01).
    """
    df = pd.read_excel(path, dtype=str, engine="openpyxl", engine_kwargs={"read_only": True})
    # openpyxl yields NaN for empty cells; coerce to "" so raw_row stays dict[str, str].
    return df.fillna("")


def load_assets(path: str | Path) -> tuple[pd.DataFrame, ColumnMapping]:
    """Read an asset inventory and return ``(dataframe, proposed ColumnMapping)``.

    Raises ``UnknownSchemaError`` only when the sheet is empty/unreadable. An unknown *extra*
    column is NOT an error — it is surfaced via ``ColumnMapping.unmapped_columns`` so the
    assessor confirms before the normalized data is trusted (EVID-10).
    """
    p = Path(path)
    try:
        df = _read_xlsx(p) if p.suffix.lower() in _XLSX_SUFFIXES else _read_csv(p)
    except UnknownSchemaError:
        raise
    except Exception as exc:  # unreadable bytes / corrupt workbook -> fail loud
        raise UnknownSchemaError(
            f"could not read asset inventory {p.name!r}: {exc}"
        ) from exc

    if df.shape[1] == 0 or df.shape[0] == 0:
        raise UnknownSchemaError(
            f"asset inventory {p.name!r} has no data rows/columns; refusing to guess a schema"
        )

    mapping = propose_mapping([str(c) for c in df.columns])
    return df, mapping


def _raw_row(row: pd.Series) -> dict[str, str]:
    """Verbatim source row as ``dict[str, str]`` (audit + re-decode anchor)."""
    return {str(k): ("" if v is None else str(v)) for k, v in row.items()}


def _normalize_value(raw_row: dict[str, str], source_col: str | None) -> str | None:
    if source_col is None:
        return None
    value = raw_row.get(source_col)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _asset_from_raw_row(raw_row: dict[str, str], mapping: ColumnMapping) -> Asset:
    """Build a normalized ``Asset`` from a verbatim row + a ColumnMapping.

    Only the five EVID-10 ``ColumnMapping`` fields are mappable; ``vendor``/``purdue_level``
    are not in the frozen contract, so they stay ``None`` while their source columns remain
    preserved verbatim in ``raw_row`` (surfaced as unmapped, never silently dropped).
    """
    return Asset(
        name=_normalize_value(raw_row, mapping.name),
        ip=_normalize_value(raw_row, mapping.ip),
        asset_type=_normalize_value(raw_row, mapping.asset_type),
        zone=_normalize_value(raw_row, mapping.zone),
        criticality=_normalize_value(raw_row, mapping.criticality),
        raw_row=raw_row,
    )


def _provenance(source_file_id: str, row: int, col: str | None) -> Provenance:
    return Provenance(
        span=SourceSpan(source_file_id=source_file_id, row=row, col=col),
        parser=PARSER_ID,
        parser_version=PARSER_VERSION,
        extraction_confidence=1.0,  # deterministic parse
        extracted_at=datetime.now(UTC),
    )


def parse_assets(path: str | Path, engagement_id: str) -> list[EvidenceItem]:
    """Registry entrypoint: normalize an asset inventory into ``Asset`` EvidenceItems.

    Uses the auto-proposed ``ColumnMapping`` as the default normalization (an assessor can
    later remap + re-normalize via ``review.set_column_mapping`` → ``apply_mapping``). Each
    emitted item carries a ``Provenance`` with its 1-based source row and the verbatim
    ``raw_row``. Signature matches the registry ``Parser`` type: ``(path, engagement_id)``.
    """
    p = Path(path)
    df, mapping = load_assets(p)
    source_file_id = f"file:{p.name}"

    items: list[EvidenceItem] = []
    for offset, (_idx, row) in enumerate(df.iterrows()):
        source_row = offset + _HEADER_ROW_OFFSET  # 1-based, header occupies row 1
        raw_row = _raw_row(row)
        asset = _asset_from_raw_row(raw_row, mapping)
        item = EvidenceItem(
            id=f"{engagement_id}:asset:{source_row}",
            engagement_id=engagement_id,
            evidence_type="asset_inventory",
            payload=asset,
            provenance=_provenance(source_file_id, source_row, col=None),
        )
        items.append(item)
    return items


def apply_mapping(item: EvidenceItem, mapping: ColumnMapping) -> EvidenceItem:
    """Re-normalize an existing Asset item from its preserved ``raw_row`` + a new mapping.

    This is the ``review.set_column_mapping`` re-normalization hook (signature
    ``(EvidenceItem, ColumnMapping) -> EvidenceItem``). ``raw_row`` is the durable verbatim
    anchor, so remapping is lossless: the assessor can re-point any field at any source
    column. ``review.set_column_mapping`` stamps ``review_status = corrected`` after this.
    Non-asset payloads are returned unchanged (defensive — only assets are remappable).
    """
    if not isinstance(item.payload, Asset):
        return item
    renormalized = _asset_from_raw_row(item.payload.raw_row, mapping)
    return item.model_copy(update={"payload": renormalized})


# ---- self-registration (no edits to the frozen 02-01 core) ----
register_parser("asset_inventory", parse_assets)
register_remap_hook(apply_mapping)
