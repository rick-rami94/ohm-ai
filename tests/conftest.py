"""Shared pytest fixtures for the evidence pipeline test suite.

Provides:
- ``tmp_engagement_root``: an isolated, ``tmp_path``-based engagements directory so every
  test runs against a throwaway per-engagement storage root (EVID-01 isolation testing).
- ``golden_fixture``: a loader that reads a golden ``input.*`` + ``expected.json`` pair from
  ``tests/evidence/fixtures/<type>/`` for deterministic parser round-trip assertions.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "evidence" / "fixtures"


@pytest.fixture
def tmp_engagement_root(tmp_path: Path) -> Path:
    """A throwaway engagements/ root under tmp_path for isolation-safe tests."""
    root = tmp_path / "engagements"
    root.mkdir(parents=True, exist_ok=True)
    return root


@pytest.fixture
def golden_fixture() -> Callable[[str], tuple[Path, dict]]:
    """Return a loader: given an evidence-type fixture name, yield (input_path, expected).

    Reads ``tests/evidence/fixtures/<type>/input.*`` (the single non-expected file) and
    ``tests/evidence/fixtures/<type>/expected.json``. Raises FileNotFoundError if either
    is missing so a missing golden fixture fails loud rather than silently passing.
    """

    def _load(fixture_type: str) -> tuple[Path, dict]:
        fixture_dir = FIXTURES_DIR / fixture_type
        if not fixture_dir.is_dir():
            raise FileNotFoundError(f"No golden fixture directory: {fixture_dir}")
        expected_path = fixture_dir / "expected.json"
        if not expected_path.is_file():
            raise FileNotFoundError(f"Missing expected.json in {fixture_dir}")
        input_candidates = [
            p for p in fixture_dir.iterdir() if p.is_file() and p.name.startswith("input.")
        ]
        if not input_candidates:
            raise FileNotFoundError(f"No input.* file in {fixture_dir}")
        input_path = input_candidates[0]
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        return input_path, expected

    return _load
