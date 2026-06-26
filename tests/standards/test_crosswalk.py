"""SC3 / STD-03/04 — deterministic, bidirectional, provenance-bearing CSF<->800-53 resolver."""

from __future__ import annotations

from pathlib import Path

from ohm_ai.standards.crosswalk import to_800_53, to_csf
from ohm_ai.standards.models import Relationship


def test_to_800_53_returns_provenance_bearing_edges(catalog_db: Path) -> None:
    edges = to_800_53("PR.AA-01", db_path=catalog_db)
    assert edges, "expected >=1 crosswalk edge for PR.AA-01"
    for e in edges:
        assert e.source_id == "PR.AA-01"
        assert e.source_framework == "CSF"
        assert e.target_id                               # target present
        assert e.target_framework == "SP800-53"
        assert e.source                                  # D-06 provenance
        assert e.target_doc_version == "Rev 5"           # D-06 final target version
        assert isinstance(e.relationship, Relationship)  # D-13 typed NIST-OLIR relationship
        assert isinstance(e.bridged_from_1_1, bool)      # D-06 bridge lineage flag


def test_to_800_53_is_many_to_many(catalog_db: Path) -> None:
    # PR.AA-01 maps to two 800-53 controls in the fixture (D-11 many-to-many).
    edges = to_800_53("PR.AA-01", db_path=catalog_db)
    target_ids = {e.target_id for e in edges}
    assert len(target_ids) >= 2, f"expected PR.AA-01 to map to >=2 controls, got {target_ids}"


def test_bidirectional_reverse_edge_resolves(catalog_db: Path) -> None:
    # Pitfall 5: 800-53 -> CSF must resolve, not just CSF -> 800-53.
    forward = to_800_53("PR.AA-01", db_path=catalog_db)
    assert forward
    a_target_id = forward[0].target_id
    reverse = to_csf(a_target_id, db_path=catalog_db)
    assert reverse, f"reverse lookup for {a_target_id} returned nothing"
    assert any(e.source_id == "PR.AA-01" for e in reverse)


def test_relationship_uses_nist_olir_vocabulary(catalog_db: Path) -> None:
    # D-13: relationships are drawn from the official NIST OLIR vocabulary.
    edges = to_800_53("PR.IR-01", db_path=catalog_db)
    assert edges
    valid = set(Relationship)
    for e in edges:
        assert e.relationship in valid


def test_bridged_from_1_1_edge_present(catalog_db: Path) -> None:
    # D-06: at least one fixture edge is bridged from a CSF-1.1-authored OLIR mapping.
    edges = to_800_53("PR.AA-01", db_path=catalog_db)
    assert any(e.bridged_from_1_1 for e in edges)
    bridged = next(e for e in edges if e.bridged_from_1_1)
    assert bridged.source_doc_version == "CSF 1.1"
    assert bridged.source == "OLIR"


def test_resolver_is_deterministic(catalog_db: Path) -> None:
    a = to_800_53("PR.AA-01", db_path=catalog_db)
    b = to_800_53("PR.AA-01", db_path=catalog_db)
    assert [(e.target_id, e.relationship) for e in a] == [
        (e.target_id, e.relationship) for e in b
    ]


def test_unmapped_id_returns_empty(catalog_db: Path) -> None:
    assert to_800_53("PR.ZZ-99", db_path=catalog_db) == []
