"""SC1 / STD-01 — catalog query returns structured NIST records for both frameworks.

Also SC2 / STD-02 — every control carries an authored rubric paraphrase + a public NIST
``source_ref`` citation (all NIST content is US public-domain; ADR-001).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ohm_ai.standards.catalog import get_requirement, list_by_framework

ALL_FRAMEWORKS = ["CSF", "SP800-53"]


def test_get_requirement_returns_record_with_metadata(catalog_db: Path) -> None:
    req = get_requirement("SC-7", db_path=catalog_db)
    assert req is not None
    assert req.control_id == "SC-7"
    assert req.framework == "SP800-53"
    assert req.edition == "SP 800-53 Rev 5"           # D-03/D-09 edition populated
    assert req.control_family == "SC"                  # 800-53 framework-specific field
    assert req.baseline == ["low", "moderate", "high"]  # 800-53B baseline membership
    assert req.ot_overlay is True                      # SP 800-82 OT overlay touches SC-7


def test_get_requirement_missing_returns_none(catalog_db: Path) -> None:
    assert get_requirement("NOPE-99", db_path=catalog_db) is None


@pytest.mark.parametrize("framework", ALL_FRAMEWORKS)
def test_list_by_framework_returns_records_for_each_framework(
    framework: str, catalog_db: Path
) -> None:
    rows = list_by_framework(framework, db_path=catalog_db)
    assert rows, f"no records for framework {framework}"
    for r in rows:
        assert r.framework == framework
        # D-03 required metadata is non-null for every record.
        assert r.control_id
        assert r.part
        assert r.edition


def test_csf_records_carry_function_and_category(catalog_db: Path) -> None:
    csf = list_by_framework("CSF", db_path=catalog_db)
    assert csf
    for r in csf:
        assert r.function, f"{r.control_id} missing CSF function"
        assert r.category, f"{r.control_id} missing CSF category"


def test_800_53_records_carry_family_and_overlay(catalog_db: Path) -> None:
    controls = list_by_framework("SP800-53", db_path=catalog_db)
    assert controls
    for r in controls:
        assert r.control_family, f"{r.control_id} missing 800-53 control family"
        assert isinstance(r.ot_overlay, bool)
    # At least one control is flagged with the SP 800-82 OT overlay + a tailoring note.
    overlaid = [r for r in controls if r.ot_overlay]
    assert overlaid, "expected >=1 control flagged with the 800-82 OT overlay"
    assert all(r.ot_tailoring for r in overlaid), "OT-overlaid controls must carry a tailoring note"


def test_baseline_is_subset_of_low_moderate_high(catalog_db: Path) -> None:
    valid = {"low", "moderate", "high"}
    for r in list_by_framework("SP800-53", db_path=catalog_db):
        if r.baseline is not None:
            assert set(r.baseline) <= valid, f"{r.control_id} has an invalid baseline value"


def test_every_record_has_a_public_source_ref(catalog_db: Path) -> None:
    # SC2 / STD-02: NIST public-domain content cites its public source (no copyright seam).
    for framework in ALL_FRAMEWORKS:
        for r in list_by_framework(framework, db_path=catalog_db):
            assert r.source_ref, f"{r.control_id} missing a public NIST source_ref"
            assert "NIST" in r.source_ref
