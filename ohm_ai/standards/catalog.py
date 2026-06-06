"""Catalog query API over the built SQLite catalog (D-03).

Pure SQL reads via SQLModel ``select`` — no LLM, no network. Opens the built
``catalog.db`` (rebuild it first with ``ohm-standards build``).
"""

from __future__ import annotations

from pathlib import Path

from sqlmodel import Session, create_engine, select

from ohm_ai.standards.build import DEFAULT_DB_PATH
from ohm_ai.standards.models import Requirement


def _engine(db_path: str | Path):
    return create_engine(f"sqlite:///{Path(db_path)}")


def get_requirement(
    control_id: str, db_path: str | Path = DEFAULT_DB_PATH
) -> Requirement | None:
    """Return the requirement record for a stable control id, or None if absent."""
    with Session(_engine(db_path)) as session:
        return session.exec(
            select(Requirement).where(Requirement.control_id == control_id)
        ).first()


def list_by_framework(
    framework: str, db_path: str | Path = DEFAULT_DB_PATH
) -> list[Requirement]:
    """Return all requirement records for a framework, ordered by control id."""
    with Session(_engine(db_path)) as session:
        return list(
            session.exec(
                select(Requirement)
                .where(Requirement.framework == framework)
                .order_by(Requirement.control_id)
            )
        )
