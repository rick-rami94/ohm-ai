"""Tests for the EVID-02 asset-inventory parser + EVID-10 column-mapping correction.

Golden round-trip (CSV + XLSX parity), provenance row spans, raw_row preservation,
column-mapping proposal (unmapped columns surfaced), and the assessor remap
re-normalization (review_status -> corrected) wired through the 02-01 review contract.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ohm_ai.evidence.model import Asset, EvidenceItem, ReviewStatus
from ohm_ai.evidence.parsers.assets import (
    apply_mapping,
    load_assets,
    parse_assets,
    propose_mapping,
)
from ohm_ai.evidence.registry import get_parser, is_registered
from ohm_ai.evidence.review import ColumnMapping, set_column_mapping

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "assets"
CSV_PATH = FIXTURE_DIR / "input.csv"
XLSX_PATH = FIXTURE_DIR / "input.xlsx"

ENG = "eng-assets"


def _payload_dict(item: EvidenceItem) -> dict:
    return item.payload.model_dump()


def test_parse_csv_matches_golden(
    golden_fixture: Callable[[str], tuple[Path, dict]],
):
    _input, expected = golden_fixture("assets")
    items = parse_assets(CSV_PATH, ENG)

    assert len(items) == len(expected["assets"])
    for item, exp in zip(items, expected["assets"], strict=True):
        assert _payload_dict(item) == exp["payload"]
        assert item.provenance.span.row == exp["row"]


def test_parse_xlsx_matches_csv_and_golden(
    golden_fixture: Callable[[str], tuple[Path, dict]],
):
    _input, expected = golden_fixture("assets")
    csv_items = parse_assets(CSV_PATH, ENG)
    xlsx_items = parse_assets(XLSX_PATH, ENG)

    # engine parity: CSV and XLSX normalize to the same Asset payloads
    assert [_payload_dict(i) for i in xlsx_items] == [
        _payload_dict(i) for i in csv_items
    ]
    for item, exp in zip(xlsx_items, expected["assets"], strict=True):
        assert _payload_dict(item) == exp["payload"]
        assert item.provenance.span.row == exp["row"]


def test_propose_mapping_surfaces_unmapped_columns(
    golden_fixture: Callable[[str], tuple[Path, dict]],
):
    _input, expected = golden_fixture("assets")
    df, mapping = load_assets(CSV_PATH)
    proposed = propose_mapping(list(df.columns))

    assert isinstance(proposed, ColumnMapping)
    assert proposed.unmapped_columns == expected["unmapped_columns"]
    # the messy OT headers are mapped to the right Asset fields
    assert proposed.name == "Device Name"
    assert proposed.ip == "IP Addr"
    assert proposed.asset_type == "Type"
    assert proposed.zone == "Zone"
    assert proposed.criticality == "Crit"


def test_every_asset_has_provenance_row_and_parser():
    items = parse_assets(CSV_PATH, ENG)
    for item in items:
        assert item.provenance.span.row is not None
        assert item.provenance.parser  # non-empty parser id
        assert item.provenance.parser_version
        assert item.engagement_id == ENG


def test_raw_row_preserved_verbatim(
    golden_fixture: Callable[[str], tuple[Path, dict]],
):
    _input, expected = golden_fixture("assets")
    items = parse_assets(CSV_PATH, ENG)
    for item, exp in zip(items, expected["assets"], strict=True):
        assert isinstance(item.payload, Asset)
        assert item.payload.raw_row == exp["payload"]["raw_row"]


def test_parser_self_registers_in_registry():
    assert is_registered("asset_inventory")
    assert get_parser("asset_inventory") is parse_assets


def test_apply_mapping_renormalizes_from_raw_row():
    items = parse_assets(CSV_PATH, ENG)
    first = items[0]
    # initial: criticality came from "Crit"
    assert isinstance(first.payload, Asset)
    assert first.payload.criticality == "High"

    # assessor remaps criticality to a different (previously unmapped) column
    remap = ColumnMapping(
        name="Device Name",
        ip="IP Addr",
        asset_type="Type",
        zone="Zone",
        criticality="Vendor",  # deliberately remap to surface re-normalization
        unmapped_columns=["Crit", "Notes"],
    )
    renorm = apply_mapping(first, remap)
    assert isinstance(renorm.payload, Asset)
    assert renorm.payload.criticality == "Siemens"  # re-read from raw_row["Vendor"]
    # raw_row is preserved verbatim across re-normalization
    assert renorm.payload.raw_row == first.payload.raw_row


def test_set_column_mapping_remap_sets_corrected(tmp_engagement_root: Path):
    from ohm_ai.evidence.isolation import engagement_db_path
    from ohm_ai.evidence.store import EvidenceStore

    items = parse_assets(CSV_PATH, ENG)
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, ENG), ENG)
    for item in items:
        store.save_item(item)

    target = items[0]
    remap = ColumnMapping(
        name="Device Name",
        ip="IP Addr",
        asset_type="Type",
        zone="Zone",
        criticality="Vendor",
        unmapped_columns=["Crit", "Notes"],
    )
    updated = set_column_mapping(target.id, ENG, tmp_engagement_root, remap)

    assert updated.review_status == ReviewStatus.CORRECTED
    assert isinstance(updated.payload, Asset)
    assert updated.payload.criticality == "Siemens"
