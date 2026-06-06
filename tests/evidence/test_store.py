"""Tests for per-engagement store + registry + ingest end-to-end slice (EVID-01)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from ohm_ai.evidence.errors import UnknownEvidenceTypeError
from ohm_ai.evidence.ingest import ingest_file
from ohm_ai.evidence.isolation import engagement_db_path
from ohm_ai.evidence.model import (
    Asset,
    EvidenceItem,
    Provenance,
    ReviewStatus,
    SourceSpan,
)
from ohm_ai.evidence.registry import (
    clear_registry,
    get_parser,
    register_parser,
)
from ohm_ai.evidence.store import EvidenceStore


@pytest.fixture(autouse=True)
def _clean_registry():
    clear_registry()
    yield
    clear_registry()


def _make_item(engagement_id: str, item_id: str, name: str) -> EvidenceItem:
    return EvidenceItem(
        id=item_id,
        engagement_id=engagement_id,
        evidence_type="asset_inventory",
        payload=Asset(name=name, raw_row={"Name": name}),
        provenance=Provenance(
            span=SourceSpan(source_file_id="sha256:abc", row=1),
            parser="test",
            parser_version="0.0.1",
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        ),
    )


def test_cross_engagement_isolation(tmp_engagement_root: Path):
    """EVID-01: a query scoped to engagement A never returns engagement B's items."""
    store_a = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    store_b = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-B"), "eng-B")
    store_a.save_item(_make_item("eng-A", "a1", "PLC-A1"))
    store_a.save_item(_make_item("eng-A", "a2", "PLC-A2"))
    store_b.save_item(_make_item("eng-B", "b1", "PLC-B1"))

    a_items = store_a.query_items("eng-A")
    assert {i.id for i in a_items} == {"a1", "a2"}
    assert all(i.engagement_id == "eng-A" for i in a_items)
    # the B item never appears in an A-scoped query
    assert "b1" not in {i.id for i in a_items}


def test_every_persisted_row_has_engagement_id(tmp_engagement_root: Path):
    db = engagement_db_path(tmp_engagement_root, "eng-A")
    store = EvidenceStore(db, "eng-A")
    store.save_item(_make_item("eng-A", "a1", "PLC-A1"))
    # direct read: every row carries a non-null engagement_id
    rows = store.raw_engagement_ids()
    assert rows == ["eng-A"]
    assert all(r is not None for r in rows)


def test_query_filters_by_review_status(tmp_engagement_root: Path):
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    item = _make_item("eng-A", "a1", "PLC-A1")
    store.save_item(item)
    confirmed = item.model_copy(update={"review_status": ReviewStatus.CONFIRMED})
    store.update_item(confirmed)
    unreviewed = store.query_items("eng-A", review_status=ReviewStatus.UNREVIEWED)
    assert unreviewed == []
    got = store.query_items("eng-A", review_status=ReviewStatus.CONFIRMED)
    assert {i.id for i in got} == {"a1"}


def test_get_parser_unknown_raises():
    with pytest.raises(UnknownEvidenceTypeError):
        get_parser("nonexistent")


def test_register_and_get_parser():
    def _p(path: Path, engagement_id: str):  # noqa: ANN202
        return []

    register_parser("asset_inventory", _p)
    assert get_parser("asset_inventory") is _p


def test_ingest_unknown_type_fails_loud(tmp_engagement_root: Path):
    """ingest_file raises UnknownEvidenceTypeError on an unregistered type (no silent skip)."""
    f = tmp_engagement_root / "mystery.zzz"
    f.write_bytes(b"unknowable content")
    with pytest.raises(UnknownEvidenceTypeError):
        ingest_file("eng-A", tmp_engagement_root, f, declared_name="mystery.zzz")


def test_ingest_persists_isolated_items(tmp_engagement_root: Path):
    """ingest_file routes via registry, stamps engagement_id + provenance, persists rows."""
    captured: dict = {}

    def _csv_parser(blob_path: Path, engagement_id: str) -> list[EvidenceItem]:
        captured["called_with"] = (blob_path, engagement_id)
        return [_make_item(engagement_id, "ing-1", "PLC-Ingested")]

    register_parser("asset_inventory", _csv_parser)
    f = tmp_engagement_root / "assets.csv"
    f.write_bytes(b"Name,IP\nPLC-Ingested,10.0.0.1\n")

    items = ingest_file("eng-A", tmp_engagement_root, f, declared_name="assets.csv")
    assert len(items) >= 1
    assert all(i.engagement_id == "eng-A" for i in items)

    # persisted and engagement-isolated
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    persisted = store.query_items("eng-A")
    assert {i.id for i in persisted} == {"ing-1"}
    assert store.raw_engagement_ids() == ["eng-A"]
    # parser received the engagement_id (isolation propagated to the parser)
    assert captured["called_with"][1] == "eng-A"
