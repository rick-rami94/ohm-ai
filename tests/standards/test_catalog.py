"""SC1 / STD-01 — catalog query returns structured records for all four frameworks.

Also SC2 / STD-02 — ``test_no_verbatim_62443`` structurally blocks verbatim 62443 text
and asserts the ``verbatim_source_ref`` Phase-4 seam is present and empty.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ohm_ai.standards.catalog import get_requirement, list_by_framework
from ohm_ai.standards.models import Requirement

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


def test_3_2_records_carry_sl_t_slot(catalog_db: Path) -> None:
    # -3-2 framework-specific field (D-03): every record exposes the sl_t slot, and the
    # SL-T-determining workflow step (ZCR 5) carries a concrete target SL.
    rows = list_by_framework("62443-3-2", db_path=catalog_db)
    assert rows
    for r in rows:
        assert hasattr(r, "sl_t")  # slot present on every -3-2 record
    zcr5 = get_requirement("ZCR 5", db_path=catalog_db)
    assert zcr5 is not None and zcr5.sl_t is not None and zcr5.sl_t in (1, 2, 3, 4)


# --- SC2 / STD-02: zero verbatim 62443 text + verbatim_source_ref seam ---

# Representative verbatim phrasing from the actual IEC 62443 standards. NONE of these
# may appear in any 62443-framework rubric — the repo ships only Rick-authored paraphrase.
VERBATIM_62443_DENYLIST = [
    "The control system shall provide the capability to",  # canonical 62443-3-3 SR stem
    "uniquely identify and authenticate all human users",
    "Requirement Enhancement",
    "establish and maintain an industrial automation and control system",
]

_62443_FRAMEWORKS = ["62443-3-3", "62443-3-2", "62443-2-1"]


def test_no_verbatim_62443(catalog_db: Path) -> None:
    for framework in _62443_FRAMEWORKS:
        for r in list_by_framework(framework, db_path=catalog_db):
            text = (r.rubric or "")
            # 62443 rubric is freshly-authored placeholder (or empty), never verbatim.
            for phrase in VERBATIM_62443_DENYLIST:
                assert phrase.lower() not in text.lower(), (
                    f"verbatim 62443 phrase found in {r.control_id}: {phrase!r}"
                )
            # Phase-1 fixtures carry the explicit PLACEHOLDER marker (or are empty).
            assert text == "" or "PLACEHOLDER" in text, (
                f"{r.control_id} rubric is neither empty nor marked PLACEHOLDER"
            )


def test_verbatim_source_ref_seam_present_and_empty(catalog_db: Path) -> None:
    # The Phase-4 bring-your-own-licensed-copy seam exists on the model and is empty now.
    assert "verbatim_source_ref" in Requirement.model_fields
    for framework in _62443_FRAMEWORKS:
        for r in list_by_framework(framework, db_path=catalog_db):
            assert r.verbatim_source_ref is None
