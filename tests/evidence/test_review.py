"""Tests for the EVID-10 assessor review/correction backend contract."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from ohm_ai.evidence.isolation import engagement_db_path
from ohm_ai.evidence.model import (
    Asset,
    EvidenceItem,
    Provenance,
    ReviewStatus,
    SourceSpan,
)
from ohm_ai.evidence.review import (
    ColumnMapping,
    confirm_item,
    list_unreviewed,
    reject_item,
    set_column_mapping,
)
from ohm_ai.evidence.store import EvidenceStore


def _seed(root: Path, engagement_id: str, item_id: str) -> EvidenceItem:
    item = EvidenceItem(
        id=item_id,
        engagement_id=engagement_id,
        evidence_type="asset_inventory",
        payload=Asset(name="PLC", raw_row={"Name": "PLC"}),
        provenance=Provenance(
            span=SourceSpan(source_file_id="sha256:x", row=1),
            parser="test",
            parser_version="0.0.1",
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        ),
    )
    store = EvidenceStore(engagement_db_path(root, engagement_id), engagement_id)
    store.save_item(item)
    return item


def test_confirm_item_transitions_to_confirmed(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    updated = confirm_item("a1", "eng-A", tmp_engagement_root)
    assert updated.review_status == ReviewStatus.CONFIRMED


def test_reject_item_transitions_to_rejected(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    updated = reject_item("a1", "eng-A", tmp_engagement_root)
    assert updated.review_status == ReviewStatus.REJECTED


def test_set_column_mapping_transitions_to_corrected(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    mapping = ColumnMapping(name="Hostname", ip="Address", unmapped_columns=["Notes"])
    updated = set_column_mapping("a1", "eng-A", tmp_engagement_root, mapping)
    assert updated.review_status == ReviewStatus.CORRECTED


def test_transition_is_persisted_and_overwrites_prior(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    confirm_item("a1", "eng-A", tmp_engagement_root)
    # reject overwrites the prior confirmed value, and it is persisted
    reject_item("a1", "eng-A", tmp_engagement_root)
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    reloaded = store.get_item("a1", "eng-A")
    assert reloaded is not None
    assert reloaded.review_status == ReviewStatus.REJECTED


def test_list_unreviewed_returns_only_unreviewed_for_engagement(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    _seed(tmp_engagement_root, "eng-A", "a2")
    _seed(tmp_engagement_root, "eng-B", "b1")
    confirm_item("a1", "eng-A", tmp_engagement_root)  # a1 leaves the unreviewed set

    unreviewed = list_unreviewed("eng-A", tmp_engagement_root)
    ids = {i.id for i in unreviewed}
    assert ids == {"a2"}
    # never crosses into engagement B
    assert "b1" not in ids
    assert all(i.review_status == ReviewStatus.UNREVIEWED for i in unreviewed)


def test_column_mapping_surfaces_unmapped_columns():
    mapping = ColumnMapping(name="H", unmapped_columns=["Extra1", "Extra2"])
    assert mapping.unmapped_columns == ["Extra1", "Extra2"]
    # unmapped fields default to None, nothing silently dropped
    assert mapping.asset_type is None


def test_confirm_unknown_item_raises(tmp_engagement_root: Path):
    _seed(tmp_engagement_root, "eng-A", "a1")
    with pytest.raises(KeyError):
        confirm_item("does-not-exist", "eng-A", tmp_engagement_root)
