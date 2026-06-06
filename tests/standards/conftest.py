"""Pytest fixtures for the standards-as-data suite.

``catalog_db`` builds a fresh temp SQLite from the committed fixture seed set + the
fixture allow-list into a ``tmp_path`` and yields its path, so every test runs against
an isolated freshly-built DB and never touches the committed/rebuildable ``catalog.db``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ohm_ai.standards.build import (
    DEFAULT_ALLOWLIST_PATH,
    DEFAULT_SEED_DIR,
    build,
)

# Committed fixture inputs (the same seeds the real build uses in Plan 01-01).
FIXTURE_SEED_DIR: Path = DEFAULT_SEED_DIR
FIXTURE_ALLOWLIST: Path = DEFAULT_ALLOWLIST_PATH


@pytest.fixture
def catalog_db(tmp_path: Path) -> Path:
    """Build a temp SQLite from the fixture seeds + allow-list; yield its path."""
    db_path = tmp_path / "catalog.db"
    build(db_path=db_path, seed_dir=FIXTURE_SEED_DIR, allowlist_path=FIXTURE_ALLOWLIST)
    return db_path
