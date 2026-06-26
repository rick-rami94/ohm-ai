"""D-08 — two clean rebuilds from identical seeds produce content-identical SQLite.

Determinism here is purely about the build step (no LLM in this phase): stable sort
order, no embedded timestamps in rows, content-hash equality across rebuilds. If this
test fails, the fix is in ``build.py`` (sort order / timestamp removal), not here.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from sqlmodel import Session, create_engine, select

from ohm_ai.standards.build import (
    DEFAULT_ALLOWLIST_PATH,
    DEFAULT_SEED_DIR,
    build,
)
from ohm_ai.standards.models import CrosswalkEdge, Requirement


def _canonical_dump(db_path: Path) -> str:
    """Serialize catalog + crosswalk rows in a stable ORDER BY into a single string."""
    engine = create_engine(f"sqlite:///{db_path}")
    parts: list[str] = []
    with Session(engine) as session:
        reqs = session.exec(
            select(Requirement).order_by(Requirement.framework, Requirement.control_id)
        )
        for r in reqs:
            parts.append(
                "REQ|"
                + "|".join(
                    str(x)
                    for x in (
                        r.framework,
                        r.control_id,
                        r.edition,
                        r.part,
                        r.rubric,
                        r.source_ref,
                        r.cross_refs,
                        r.function,
                        r.category,
                        r.control_family,
                        r.baseline,
                        r.ot_overlay,
                        r.ot_tailoring,
                    )
                )
            )
        edges = session.exec(
            select(CrosswalkEdge).order_by(
                CrosswalkEdge.source_id,
                CrosswalkEdge.target_id,
                CrosswalkEdge.relationship,
            )
        )
        for e in edges:
            parts.append(
                "EDGE|"
                + "|".join(
                    str(x)
                    for x in (
                        e.source_id,
                        e.source_framework,
                        e.target_id,
                        e.target_framework,
                        e.relationship,
                        e.rationale,
                        e.source,
                        e.source_doc_version,
                        e.bridged_from_1_1,
                        e.target_doc_version,
                    )
                )
            )
    engine.dispose()
    return "\n".join(parts)


def _build_to(tmp_path: Path, name: str) -> Path:
    db_path = tmp_path / name
    build(db_path=db_path, seed_dir=DEFAULT_SEED_DIR, allowlist_path=DEFAULT_ALLOWLIST_PATH)
    return db_path


def test_two_rebuilds_are_content_identical(tmp_path: Path) -> None:
    db_a = _build_to(tmp_path, "a.db")
    db_b = _build_to(tmp_path, "b.db")
    hash_a = hashlib.sha256(_canonical_dump(db_a).encode("utf-8")).hexdigest()
    hash_b = hashlib.sha256(_canonical_dump(db_b).encode("utf-8")).hexdigest()
    assert hash_a == hash_b, "rebuild produced non-identical catalog content (D-08 broken)"


def test_rebuild_is_idempotent_over_same_path(tmp_path: Path) -> None:
    # Building twice into the SAME path (drop+recreate) yields identical content.
    db_path = tmp_path / "same.db"
    build(db_path=db_path, seed_dir=DEFAULT_SEED_DIR, allowlist_path=DEFAULT_ALLOWLIST_PATH)
    first = hashlib.sha256(_canonical_dump(db_path).encode("utf-8")).hexdigest()
    build(db_path=db_path, seed_dir=DEFAULT_SEED_DIR, allowlist_path=DEFAULT_ALLOWLIST_PATH)
    second = hashlib.sha256(_canonical_dump(db_path).encode("utf-8")).hexdigest()
    assert first == second
