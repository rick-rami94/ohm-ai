"""Deterministic bidirectional NIST CSF 2.0 <-> SP 800-53 crosswalk resolver (D-11).

Pure SQL lookup over the ``crosswalk_edge`` table — NEVER an LLM (Anti-Pattern 1),
no network. Both directions are queryable because edges are stored as rows with
indexed ``source_id`` and ``target_id`` (RESEARCH Pitfall 5).

Results are deterministically ordered so repeated calls return identical lists (D-08).
"""

from __future__ import annotations

from pathlib import Path

from sqlmodel import Session, create_engine, or_, select

from ohm_ai.standards.build import DEFAULT_DB_PATH
from ohm_ai.standards.models import CrosswalkEdge


def _engine(db_path: str | Path):
    return create_engine(f"sqlite:///{Path(db_path)}")


def _resolve(
    control_id: str, db_path: str | Path
) -> list[CrosswalkEdge]:
    """All edges touching ``control_id`` on either side, deterministically ordered.

    Matches either the ``source_id`` or the ``target_id``, so the resolver is symmetric:
    a CSF id finds its 800-53 targets and an 800-53 id finds its CSF sources.
    """
    with Session(_engine(db_path)) as session:
        return list(
            session.exec(
                select(CrosswalkEdge)
                .where(
                    or_(
                        CrosswalkEdge.source_id == control_id,
                        CrosswalkEdge.target_id == control_id,
                    )
                )
                .order_by(
                    CrosswalkEdge.source_id,
                    CrosswalkEdge.target_id,
                    CrosswalkEdge.relationship,
                )
            )
        )


def to_800_53(
    csf_id: str, db_path: str | Path = DEFAULT_DB_PATH
) -> list[CrosswalkEdge]:
    """CSF 2.0 -> SP 800-53: edges mapping a CSF subcategory onto 800-53 control(s)."""
    return [e for e in _resolve(csf_id, db_path) if e.source_id == csf_id]


def to_csf(
    control_id: str, db_path: str | Path = DEFAULT_DB_PATH
) -> list[CrosswalkEdge]:
    """SP 800-53 -> CSF 2.0: edges mapping an 800-53 control back onto CSF subcategory(ies)."""
    return [e for e in _resolve(control_id, db_path) if e.target_id == control_id]
