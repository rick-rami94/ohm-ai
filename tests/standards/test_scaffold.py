"""Tests for the 62443 ID/structure-skeleton scaffolder (Plan 01-03, Task 1).

The scaffolder is the copyright-safe automation half of D-02: it structures a
*confirmed* ID list into empty-rubric stubs. These tests pin the two load-bearing
guarantees — it invents no IDs and it writes no rubric prose.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ohm_ai.standards.scaffold import scaffold


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_scaffold_emits_one_record_per_id_all_rubric_empty(tmp_path: Path) -> None:
    records = [
        {
            "control_id": "SR 1.1",
            "part": "FR1 Identification & Authentication",
            "sl_applicability": [1, 2, 3, 4],
        },
        {
            "control_id": "SR 1.2",
            "part": "FR1 Identification & Authentication",
            "sl_applicability": [2, 3, 4],
        },
        {"control_id": "SR 2.1", "part": "FR2 Use Control", "sl_applicability": [1, 2, 3, 4]},
    ]
    out = tmp_path / "62443_3_3.yaml"

    n = scaffold("62443-3-3", "62443-3-3:2013", records, out)

    assert n == len(records)
    doc = _load(out)
    assert doc["framework"] == "62443-3-3"
    assert doc["edition"] == "62443-3-3:2013"
    assert len(doc["requirements"]) == len(records)
    # Every rubric is empty — the scaffolder never authors prose (D-02).
    assert all(r["rubric"] == "" for r in doc["requirements"])
    # Output ids == input ids, in order — no invention, no drop (D-07).
    assert [r["control_id"] for r in doc["requirements"]] == [r["control_id"] for r in records]


def test_scaffold_invents_no_ids(tmp_path: Path) -> None:
    records = [{"control_id": "SPE 1.1", "part": "Org governance", "maturity_level": 2}]
    out = tmp_path / "62443_2_1.yaml"
    scaffold("62443-2-1", "62443-2-1 Ed 2.0:2024", records, out)
    doc = _load(out)
    in_ids = {r["control_id"] for r in records}
    out_ids = {r["control_id"] for r in doc["requirements"]}
    assert out_ids == in_ids  # exactly the confirmed set — nothing added


def test_scaffold_framework_specific_slot_present(tmp_path: Path) -> None:
    # -3-3 carries sl_applicability; -3-2 carries sl_t; -2-1 carries maturity_level (D-03).
    cases = {
        "62443-3-3": (
            "sl_applicability",
            {"control_id": "SR 3.1", "part": "FR3", "sl_applicability": [1, 2]},
        ),
        "62443-3-2": ("sl_t", {"control_id": "ZCR 5", "part": "Determine SL-T", "sl_t": 3}),
        "62443-2-1": (
            "maturity_level",
            {"control_id": "SPE 2.1", "part": "Risk mgmt", "maturity_level": 1},
        ),
    }
    for framework, (slot, rec) in cases.items():
        out = tmp_path / f"{framework}.yaml"
        scaffold(framework, f"{framework}:test", [rec], out)
        doc = _load(out)
        assert slot in doc["requirements"][0], f"{framework} record missing slot {slot}"


def test_scaffold_ignores_any_supplied_rubric(tmp_path: Path) -> None:
    # Even if a confirmed record carries text in a rubric key, the scaffolder discards it
    # and emits an empty rubric — prose is human-authored only (D-02, anti-fabrication).
    records = [{"control_id": "SR 1.1", "part": "FR1", "rubric": "this should never be written"}]
    out = tmp_path / "62443_3_3.yaml"
    scaffold("62443-3-3", "62443-3-3:2013", records, out)
    doc = _load(out)
    assert doc["requirements"][0]["rubric"] == ""


def test_scaffold_rejects_unknown_framework_and_bad_records(tmp_path: Path) -> None:
    import pytest

    with pytest.raises(ValueError):
        scaffold("CSF", "CSF 2.0", [{"control_id": "GV.OC-01", "part": "x"}], tmp_path / "x.yaml")
    with pytest.raises(ValueError):
        scaffold("62443-3-3", "62443-3-3:2013", [{"part": "no id"}], tmp_path / "y.yaml")
    with pytest.raises(ValueError):  # duplicate control_id
        scaffold(
            "62443-3-3",
            "62443-3-3:2013",
            [{"control_id": "SR 1.1", "part": "a"}, {"control_id": "SR 1.1", "part": "b"}],
            tmp_path / "z.yaml",
        )


def test_scaffold_uses_safe_yaml_only() -> None:
    # Guard: the scaffolder module must never use the unsafe yaml.load.
    src = Path("ohm_ai/standards/scaffold.py").read_text(encoding="utf-8")
    assert "yaml.load(" not in src
    assert "safe_dump" in src or "safe_load" in src
