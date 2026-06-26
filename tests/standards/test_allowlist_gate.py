"""SC4 / D-10 — CSF 2.0 allow-list gate (the load-bearing correctness control).

This is THE load-bearing correctness gate of the phase. It enforces, against the REAL
vendored allow-list (Plan 01-02), that:

  * the de-withdrawn allow-list has EXACTLY 106 ids (not 185 — the naive trap),
  * the per-function counts are exactly GV:31, ID:21, PR:22, DE:11, RS:13, RC:8,
  * GOVERN (``GV.*``) is present (CSF 1.1 had no GOVERN — catches a 1.1 export),
  * a planted withdrawn CSF 1.1 id (``ID.GV-01`` / ``PR.AC-01``) is rejected by the gate
    and fails an end-to-end build, and
  * the de-withdrawal filter, run against a trimmed NIST JSON sample, drops the withdrawn
    subcategory while keeping the clean ``GV.*`` one (RESEARCH Pitfall 1).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from ohm_ai.standards.allowlist import gate_csf_ids, load_csf_allowlist
from ohm_ai.standards.build import DEFAULT_ALLOWLIST_PATH

# Withdrawn CSF 1.1 subcategory ids — these were REMOVED in CSF 2.0 and must be rejected.
WITHDRAWN_1_1_IDS = ["ID.GV-01", "PR.AC-01"]

# The de-withdrawn CSF 2.0 facts (RESEARCH §Pitfall 1 / verified live against NIST).
EXPECTED_TOTAL = 106
EXPECTED_PER_FUNCTION = {"GV": 31, "ID": 21, "PR": 22, "DE": 11, "RS": 13, "RC": 8}

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SAMPLE_FIXTURE = _REPO_ROOT / "tests" / "standards" / "fixtures" / "csf_elements_sample.json"
_BUILDER_PATH = _REPO_ROOT / "scripts" / "build_csf_allowlist.py"


def _load_builder():
    """Import the offline builder module (lives under scripts/, not on the package path)."""
    spec = importlib.util.spec_from_file_location("build_csf_allowlist", _BUILDER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("build_csf_allowlist", module)
    spec.loader.exec_module(module)
    return module


def _per_function(ids: set[str] | list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for i in ids:
        counts[i.split(".", 1)[0]] = counts.get(i.split(".", 1)[0], 0) + 1
    return counts


# --- Full-strength SC4 assertions against the REAL vendored allow-list ---


def test_allowlist_has_exactly_106_ids() -> None:
    """The de-withdrawn allow-list is EXACTLY 106 — not the naive 185 (the phase-killer)."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert len(allowlist) == EXPECTED_TOTAL, len(allowlist)


def test_allowlist_per_function_counts_exact() -> None:
    """Per-function counts must be exactly GV:31 ID:21 PR:22 DE:11 RS:13 RC:8."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert _per_function(allowlist) == EXPECTED_PER_FUNCTION


def test_govern_present() -> None:
    """GOVERN (GV.*) must be present — its absence signals a withdrawn CSF 1.1 export."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert any(i.startswith("GV.") for i in allowlist)


def test_no_withdrawn_1_1_ids_in_allowlist() -> None:
    """Zero withdrawn CSF 1.1 phantoms (ID.GV-01, PR.AC-01, any PR.IP-*/PR.PT-*)."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    for phantom in ("ID.GV-01", "PR.AC-01"):
        assert phantom not in allowlist
    assert not any(i.startswith(("PR.IP-", "PR.PT-")) for i in allowlist)


def test_load_returns_real_set() -> None:
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert "PR.AA-01" in allowlist          # a known CSF 2.0 id
    assert any(i.startswith("GV.") for i in allowlist)  # GOVERN present


def test_in_list_ids_pass() -> None:
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    in_list = {i for i in allowlist if i.startswith(("PR.", "GV."))}
    gate_csf_ids(in_list, allowlist)        # must not raise


@pytest.mark.parametrize("withdrawn_id", WITHDRAWN_1_1_IDS)
def test_planted_withdrawn_1_1_id_is_rejected(withdrawn_id: str) -> None:
    """LOAD-BEARING: a withdrawn CSF 1.1 id must trip the gate (ID.GV-01 / PR.AC-01)."""
    allowlist = load_csf_allowlist(DEFAULT_ALLOWLIST_PATH)
    assert withdrawn_id not in allowlist    # the allow-list is de-withdrawn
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
    for name in ("nist_csf_2_0.yaml", "nist_sp_800_53_r5.yaml"):
        (seed_dir / name).write_text((src / name).read_text(encoding="utf-8"), encoding="utf-8")
    # Crosswalk whose CSF source endpoint is the withdrawn 1.1 id ID.GV-01 -> gate must raise.
    (seed_dir / "crosswalk.csv").write_text(
        "source_id,source_framework,target_id,target_framework,relationship,rationale,source,"
        "source_doc_version,bridged_from_1_1,target_doc_version\n"
        "ID.GV-01,CSF,AC-2,SP800-53,subset_of,planted withdrawn id,OLIR,CSF 1.1,true,Rev 5\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Non-CSF-2.0"):
        build(
            db_path=tmp_path / "bad.db",
            seed_dir=seed_dir,
            allowlist_path=DEFAULT_ALLOWLIST_PATH,
        )


# --- De-withdrawal filter exercised against a trimmed NIST JSON sample (offline) ---


def test_de_withdrawal_filter_drops_withdrawn_keeps_clean() -> None:
    """The de-withdrawal filter drops the withdrawn sample subcategory, keeps the clean GV.*."""
    builder = _load_builder()
    sample = json.loads(_SAMPLE_FIXTURE.read_text(encoding="utf-8"))
    clean_id = sample["_clean_id"]
    withdrawn_id = sample["_withdrawn_id"]

    result = builder.extract_csf_2_0_subcategories(sample)

    assert clean_id in result, f"clean GV.* id {clean_id} was wrongly dropped"
    assert withdrawn_id not in result, f"withdrawn id {withdrawn_id} leaked past the filter"
    assert clean_id.startswith("GV."), clean_id


def test_builder_self_check_reconciles_to_106() -> None:
    """The builder's reconciliation helper accepts the real 106-id set, rejects a naive 185."""
    builder = _load_builder()
    real_ids = list(load_csf_allowlist(DEFAULT_ALLOWLIST_PATH))
    builder.assert_reconciles(real_ids)  # must not raise

    # A naive list that includes a planted withdrawn id must fail the reconciliation.
    naive = [*real_ids, "ID.GV-01"]
    with pytest.raises(SystemExit):
        builder.assert_reconciles(naive)
