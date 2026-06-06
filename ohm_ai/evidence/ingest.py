"""Ingest entrypoint: raw file -> stored blob -> typed EvidenceItem(s) -> persisted (EVID-01).

Flow (02-RESEARCH System Architecture INGEST box):
1. Read the raw bytes and store them as a sha256-addressed blob under the engagement's
   raw/ dir (isolation.store_blob — traversal-safe, size-capped).
2. Detect the ``evidence_type`` from extension + a light content sniff.
3. Fetch the parser from the registry (fail loud via UnknownEvidenceTypeError on unknown).
4. Run the parser on the stored blob; it returns EvidenceItems stamped with engagement_id
   + Provenance.
5. Persist each item via the per-engagement store.

Fail-loud discipline: an unknown evidence_type raises (never silent skip), and a parser
exception is NOT swallowed — it surfaces so a coverage hole is never hidden (Anti-Patterns;
threat T-02-05). We log ids + provenance only, never raw evidence content (threat T-02-04).
"""

from __future__ import annotations

import logging
from pathlib import Path

from ohm_ai.evidence.isolation import engagement_db_path, store_blob
from ohm_ai.evidence.model import EvidenceItem
from ohm_ai.evidence.registry import get_parser
from ohm_ai.evidence.store import EvidenceStore

logger = logging.getLogger(__name__)

# Extension -> evidence_type. Content sniffing refines ambiguous cases below.
_EXTENSION_MAP: dict[str, str] = {
    ".csv": "asset_inventory",
    ".xlsx": "asset_inventory",
    ".xlsm": "asset_inventory",
    ".nessus": "vuln_scan",
    ".cfg": "firewall_config",
    ".conf": "firewall_config",
    ".txt": "firewall_config",
    ".pdf": "document",
    ".docx": "document",
    ".png": "diagram",
    ".jpg": "diagram",
    ".jpeg": "diagram",
}


def detect_evidence_type(path: Path, data: bytes) -> str | None:
    """Best-effort evidence_type detection by extension + light content sniff.

    Returns None when the type cannot be determined (caller fails loud).
    """
    suffix = path.suffix.lower()
    # content sniff: .xml that is actually a Nessus export
    head = data[:4096].lstrip()
    if suffix == ".xml" or head.startswith(b"<?xml"):
        if b"NessusClientData" in data[:8192] or b"<Report" in data[:8192]:
            return "vuln_scan"
    return _EXTENSION_MAP.get(suffix)


def ingest_file(
    engagement_id: str,
    root: Path,
    path: Path,
    declared_name: str,
    evidence_type: str | None = None,
) -> list[EvidenceItem]:
    """Ingest one raw file into an engagement; return the persisted EvidenceItems.

    Raises UnknownEvidenceTypeError if the type cannot be detected or has no parser.
    """
    data = path.read_bytes()
    ref = store_blob(engagement_id, root, data, declared_name=declared_name)

    etype = evidence_type or detect_evidence_type(path, data)
    if etype is None:
        # fail loud: never silently skip an undetectable file
        from ohm_ai.evidence.errors import UnknownEvidenceTypeError

        raise UnknownEvidenceTypeError(
            f"Could not detect evidence_type for declared_name={declared_name!r} "
            f"(blob {ref.source_file_id}). Refusing to silently skip."
        )

    parser = get_parser(etype)  # raises UnknownEvidenceTypeError if unregistered

    # A parser exception is intentionally NOT caught here — it must surface (no log-and-continue).
    items = parser(ref.path, engagement_id)

    store = EvidenceStore(engagement_db_path(root, engagement_id), engagement_id)
    for item in items:
        if item.engagement_id != engagement_id:
            raise ValueError(
                f"parser for {etype!r} produced item {item.id!r} with mismatched "
                f"engagement_id {item.engagement_id!r}"
            )
        store.save_item(item)

    logger.info(
        "ingested evidence_type=%s engagement=%s blob=%s items=%s",
        etype,
        engagement_id,
        ref.source_file_id,
        [i.id for i in items],
    )
    return items
