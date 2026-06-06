"""SC3 / STD-03/04 — deterministic, bidirectional, provenance-bearing crosswalk resolver."""

from __future__ import annotations

from pathlib import Path

from ohm_ai.standards.crosswalk import to_62443, to_csf
from ohm_ai.standards.models import Relationship


def test_to_csf_returns_provenance_bearing_edges(catalog_db: Path) -> None:
    edges = to_csf("SR 1.1", db_path=catalog_db)
    assert edges, "expected >=1 crosswalk edge for SR 1.1"
    for e in edges:
        assert e.native_id == "SR 1.1"
        assert e.csf_id                                  # target present
        assert e.source                                  # D-06 provenance
        assert e.csf_version == "2.0"                    # D-06 final version
        assert isinstance(e.relationship, Relationship)  # D-13 typed relationship
        assert isinstance(e.bridged_from_1_1, bool)      # D-06 bridge lineage flag


def test_to_csf_is_many_to_many(catalog_db: Path) -> None:
    # SR 1.1 maps to two CSF subcategories in the fixture (D-11 many-to-many).
    edges = to_csf("SR 1.1", db_path=catalog_db)
    csf_ids = {e.csf_id for e in edges}
    assert len(csf_ids) >= 2, f"expected SR 1.1 to map to >=2 CSF ids, got {csf_ids}"


def test_bidirectional_reverse_edge_resolves(catalog_db: Path) -> None:
    # Pitfall 5: CSF -> 62443 must resolve, not just 62443 -> CSF.
    forward = to_csf("SR 1.1", db_path=catalog_db)
    assert forward
    a_csf_id = forward[0].csf_id
    reverse = to_62443(a_csf_id, db_path=catalog_db)
    assert reverse, f"reverse lookup for {a_csf_id} returned nothing"
    assert any(e.native_id == "SR 1.1" for e in reverse)


def test_bridged_from_1_1_edge_present(catalog_db: Path) -> None:
    # D-06: at least one fixture edge is bridged from a CSF 1.1 OLIR mapping.
    edges = to_csf("SR 1.1", db_path=catalog_db)
    assert any(e.bridged_from_1_1 for e in edges)
    bridged = next(e for e in edges if e.bridged_from_1_1)
    assert bridged.original_target_version == "CSF 1.1"
    assert bridged.source == "OLIR"


def test_resolver_is_deterministic(catalog_db: Path) -> None:
    a = to_csf("SR 1.1", db_path=catalog_db)
    b = to_csf("SR 1.1", db_path=catalog_db)
    assert [(e.csf_id, e.relationship) for e in a] == [
        (e.csf_id, e.relationship) for e in b
    ]


def test_unmapped_native_id_returns_empty(catalog_db: Path) -> None:
    assert to_csf("SR 9.9", db_path=catalog_db) == []
