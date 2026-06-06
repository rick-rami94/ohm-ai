"""Assessor review/correction backend contract (EVID-10) — no UI.

This is the durable function/CLI contract that Phase 9's UI will later drive (02-RESEARCH
Pattern 6). It provides the review_status state machine + persistence:

- ``list_unreviewed(engagement_id, root)`` -> only UNREVIEWED items for that engagement
- ``confirm_item(...)``  -> review_status = CONFIRMED
- ``reject_item(...)``   -> review_status = REJECTED
- ``set_column_mapping(...)`` -> review_status = CORRECTED (asset re-normalization callback
  is wired by the assets slice in 02-02 via ``register_remap_hook``; here we provide the
  state-transition + persistence machinery and the hook seam).

All transitions are scoped to an engagement_id (EVID-01) and persisted. We log item ids +
provenance only — never raw evidence content (PITFALLS Security Mistakes; threat T-02-04).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, Field

from ohm_ai.evidence.isolation import engagement_db_path
from ohm_ai.evidence.model import EvidenceItem, ReviewStatus
from ohm_ai.evidence.store import EvidenceStore

logger = logging.getLogger(__name__)


class ColumnMapping(BaseModel):
    """Maps normalized Asset fields -> detected source column headers (EVID-02/EVID-10).

    ``unmapped_columns`` surfaces every header that wasn't mapped so nothing is silently
    dropped (Anti-Patterns: never silently drop a column).
    """

    name: str | None = None
    ip: str | None = None
    asset_type: str | None = None
    zone: str | None = None
    criticality: str | None = None
    unmapped_columns: list[str] = Field(default_factory=list)


# The assets slice (02-02) registers a re-normalization callback here. Signature:
#   (item: EvidenceItem, mapping: ColumnMapping) -> EvidenceItem
RemapHook = Callable[[EvidenceItem, ColumnMapping], EvidenceItem]
_remap_hook: RemapHook | None = None


def register_remap_hook(hook: RemapHook) -> None:
    """Wire the asset re-normalization callback (filled by the assets slice in 02-02)."""
    global _remap_hook
    _remap_hook = hook


def _store(engagement_id: str, root: Path) -> EvidenceStore:
    return EvidenceStore(engagement_db_path(root, engagement_id), engagement_id)


def _load(item_id: str, engagement_id: str, root: Path) -> EvidenceItem:
    item = _store(engagement_id, root).get_item(item_id, engagement_id)
    if item is None:
        raise KeyError(f"no EvidenceItem {item_id!r} in engagement {engagement_id!r}")
    return item


def list_unreviewed(engagement_id: str, root: Path) -> list[EvidenceItem]:
    """Return only UNREVIEWED items for the engagement (EVID-01 scoped)."""
    return _store(engagement_id, root).query_items(
        engagement_id, review_status=ReviewStatus.UNREVIEWED
    )


def confirm_item(item_id: str, engagement_id: str, root: Path) -> EvidenceItem:
    """Transition an item to CONFIRMED and persist (required for topology, EVID-08)."""
    return _transition(item_id, engagement_id, root, ReviewStatus.CONFIRMED)


def reject_item(item_id: str, engagement_id: str, root: Path) -> EvidenceItem:
    """Transition an item to REJECTED and persist."""
    return _transition(item_id, engagement_id, root, ReviewStatus.REJECTED)


def set_column_mapping(
    item_id: str, engagement_id: str, root: Path, mapping: ColumnMapping
) -> EvidenceItem:
    """Apply a corrected column mapping, re-normalize via the hook, mark CORRECTED, persist."""
    item = _load(item_id, engagement_id, root)
    if _remap_hook is not None:
        item = _remap_hook(item, mapping)
    item = item.model_copy(update={"review_status": ReviewStatus.CORRECTED})
    _store(engagement_id, root).update_item(item)
    logger.info(
        "review set_column_mapping item=%s engagement=%s status=%s",
        item.id,
        engagement_id,
        item.review_status,
    )
    return item


def _transition(
    item_id: str, engagement_id: str, root: Path, status: ReviewStatus
) -> EvidenceItem:
    item = _load(item_id, engagement_id, root)
    item = item.model_copy(update={"review_status": status})
    _store(engagement_id, root).update_item(item)
    logger.info(
        "review transition item=%s engagement=%s status=%s",
        item.id,
        engagement_id,
        status,
    )
    return item
