"""SC4 / D-10 — CSF 2.0 allow-list gate (the load-bearing correctness control).

The planted-withdrawn-1.1-id test is the phase's load-bearing assertion: the gate MUST
reject a withdrawn CSF 1.1 subcategory id (``ID.GV-01`` / ``PR.AC-01``) that NIST retains
in the same JSON tree (RESEARCH Pitfall 1). The full 106-count + per-function-count
assertions land against the REAL allow-list in Plan 01-02; here we prove the MECHANISM.
"""

from __future__ import annotations

import pytest

from ohm_ai.standards.allowlist import gate_csf_ids, load_csf_allowlist
from ohm_ai.standards.build import DEFAULT_ALLOWLIST_PATH

# Withdrawn CSF 1.1 subcategory ids — these were REMOVED in CSF 2.0 and must be rejected.
WITHDRAWN_1_1_IDS = ["ID.GV-01", "PR.AC-01"]


def test_load_returns_fixture_set() -> None:
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert allowlist
    assert "PR.AA-01" in allowlist          # a known fixture CSF 2.0 id
    assert any(i.startswith("GV.") for i in allowlist)  # GOVERN present


def test_in_list_ids_pass() -> None:
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    in_list = {i for i in allowlist if i.startswith(("PR.", "GV."))}
    gate_csf_ids(in_list, allowlist)        # must not raise


@pytest.mark.parametrize("withdrawn_id", WITHDRAWN_1_1_IDS)
def test_planted_withdrawn_1_1_id_is_rejected(withdrawn_id: str) -> None:
    """LOAD-BEARING: a withdrawn CSF 1.1 id must trip the gate (ID.GV-01 / PR.AC-01)."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert withdrawn_id not in allowlist    # the fixture allow-list is de-withdrawn
    with pytest.raises(ValueError, match="Non-CSF-2.0"):
        gate_csf_ids({withdrawn_id}, allowlist)


def test_gate_raises_when_govern_absent() -> None:
    """A doctored allow-list with no GOVERN (GV.*) id must be rejected (CSF 1.1 export)."""
    doctored = {"PR.AA-01", "ID.AM-01"}     # no GV.* -> looks like a CSF 1.1 export
    with pytest.raises(ValueError, match="GOVERN"):
        gate_csf_ids({"PR.AA-01"}, doctored)


def test_build_rejects_seed_referencing_withdrawn_id(tmp_path, catalog_db) -> None:
    """End-to-end: a build whose crosswalk references a withdrawn 1.1 id fails loudly."""
    from ohm_ai.standards.build import build

    # Reuse the real seeds but point at a crosswalk that references a withdrawn id.
    seed_dir = tmp_path / "seeds"
    seed_dir.mkdir()
    src = DEFAULT_ALLOWLIST_PATH.parent.parent / "seeds"
    for name in ("62443_3_3.yaml", "62443_3_2.yaml", "62443_2_1.yaml", "nist_csf_2_0.yaml"):
        (seed_dir / name).write_text((src / name).read_text(encoding="utf-8"), encoding="utf-8")
    # Crosswalk that references the withdrawn 1.1 id ID.GV-01 -> gate must raise.
    (seed_dir / "crosswalk.csv").write_text(
        "native_id,native_framework,csf_id,relationship,rationale,source,"
        "original_target_version,bridged_from_1_1,csf_version\n"
        "SR 1.1,62443-3-3,ID.GV-01,related,planted withdrawn id,OLIR,CSF 1.1,true,2.0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Non-CSF-2.0"):
        build(
            db_path=tmp_path / "bad.db",
            seed_dir=seed_dir,
            allowlist_path=DEFAULT_ALLOWLIST_PATH,
        )
