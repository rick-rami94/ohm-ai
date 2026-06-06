"""Deterministic bidirectional 62443<->CSF crosswalk resolver (D-11).

Pure SQL lookup over the ``crosswalk_edge`` table — NEVER an LLM (Anti-Pattern 1),
no network. Both directions are queryable because edges are stored as rows with
indexed ``native_id`` and ``csf_id`` (RESEARCH Pitfall 5).

Results are deterministically ordered so repeated calls return identical lists (D-08).
"""

from __future__ import annotations

from pathlib import Path

from sqlmodel import Session, create_engine, select

from ohm_ai.standards.build import DEFAULT_DB_PATH
from ohm_ai.standards.models import CrosswalkEdge


def _engine(db_path: str | Path):
    return create_engine(f"sqlite:///{Path(db_path)}")


def to_csf(
    native_id: str, db_path: str | Path = DEFAULT_DB_PATH
) -> list[CrosswalkEdge]:
    """62443 -> CSF: edges whose native id matches, ordered by CSF id then relationship."""
    with Session(_engine(db_path)) as session:
        return list(
            session.exec(
                select(CrosswalkEdge)
                .where(CrosswalkEdge.native_id == native_id)
                .order_by(CrosswalkEdge.csf_id, CrosswalkEdge.relationship)
            )
        )


def to_62443(
    csf_id: str, db_path: str | Path = DEFAULT_DB_PATH
) -> list[CrosswalkEdge]:
    """CSF -> 62443: edges whose CSF id matches, ordered by native id then relationship."""
    with Session(_engine(db_path)) as session:
        return list(
            session.exec(
                select(CrosswalkEdge)
                .where(CrosswalkEdge.csf_id == csf_id)
                .order_by(CrosswalkEdge.native_id, CrosswalkEdge.relationship)
            )
        )
