"""SC1 / STD-01 — catalog query returns structured records for all four frameworks.

(The SC2 zero-verbatim test, ``test_no_verbatim_62443``, is added in Task 4.)
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ohm_ai.standards.catalog import get_requirement, list_by_framework

ALL_FRAMEWORKS = ["62443-3-3", "62443-3-2", "62443-2-1", "CSF"]


def test_get_requirement_returns_record_with_metadata(catalog_db: Path) -> None:
    req = get_requirement("SR 1.1", db_path=catalog_db)
    assert req is not None
    assert req.control_id == "SR 1.1"
    assert req.framework == "62443-3-3"
    assert req.edition == "62443-3-3:2013"          # D-03/D-09 edition populated
    assert req.sl_applicability == [1, 2, 3, 4]      # -3-3 framework-specific field


def test_get_requirement_missing_returns_none(catalog_db: Path) -> None:
    assert get_requirement("NOPE 9.9", db_path=catalog_db) is None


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


def test_maturity_and_sl_fields_populated(catalog_db: Path) -> None:
    spe = get_requirement("SPE 1.1", db_path=catalog_db)
    assert spe is not None and spe.maturity_level is not None   # -2-1 maturity
    sr = get_requirement("SR 1.1", db_path=catalog_db)
    assert sr is not None and sr.sl_applicability                # -3-3 SL applicability
