"""Smoke test for the offline, key-free demo (`python -m ohm_ai.demo`).

Runs the full deterministic spine (catalog build -> evidence ingest -> crosswalk projection)
in a temp dir and asserts the key outputs appear. No LLM, no network, no API key.
"""

from __future__ import annotations

from ohm_ai import demo


def test_demo_runs_offline_end_to_end(capsys) -> None:
    demo.main()
    out = capsys.readouterr().out

    # 1. Catalog built with both NIST frameworks.
    assert "CSF 2.0 subcategories : 106" in out
    assert "SP 800-53 controls" in out

    # 2. Synthetic evidence ingested through the real Phase-2 pipeline.
    assert "Cascade Falls Water Treatment Plant" in out
    assert "assets normalized" in out
    assert "Firewall ACL" in out
    assert "cisco-ios" in out

    # 3. Deterministic CSF -> 800-53 crosswalk projection.
    assert "PR.IR-01" in out and "SC-7" in out

    # 4. The privacy promise is stated.
    assert "Client data never leaves the machine." in out


def test_demo_data_files_are_shipped() -> None:
    assert (demo._DEMO_DATA / "cascade_falls_assets.csv").is_file()
    assert (demo._DEMO_DATA / "cascade_falls_firewall.cfg").is_file()
