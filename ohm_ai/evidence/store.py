"""Per-engagement SQLModel persistence for EvidenceItems (EVID-01 enforcement point).

Open Question 1 (RESOLVED): Phase 2 persists EvidenceItems (with Provenance) to a
per-engagement ``evidence.sqlite`` now. The table is deliberately a thin envelope row
(scalar columns + a single JSON column holding the full validated EvidenceItem). Phase 3
can ADD finding/score/manifest tables alongside it WITHOUT migrating these evidence rows,
because the durable contract is the JSON-serialized EvidenceItem, not a wide normalized
schema. New downstream tables reference an evidence row by ``id`` + ``engagement_id``.

EVID-01 isolation is enforced structurally:
- Each engagement has its OWN sqlite file (engagements/<eid>/evidence.sqlite).
- ``engagement_id`` is a mandatory, indexed column on EVERY row.
- Every read path (get_item/query_items) REQUIRES an engagement_id argument; there is no
  all-engagements read method. A query can therefore never cross engagements.

We never log raw evidence content here — only ids + engagement scope (PITFALLS Security
Mistakes; threat T-02-04).
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine
from sqlmodel import Field, Session, SQLModel, create_engine, select

from ohm_ai.evidence.model import EvidenceItem, ReviewStatus


class EvidenceRow(SQLModel, table=True):
    """The thin envelope row. ``item_json`` holds the full validated EvidenceItem.

    Scalar columns are denormalized copies kept for indexed querying only; ``item_json`` is
    the source of truth that round-trips back into an EvidenceItem.
    """

    __tablename__ = "evidence_item"

    id: str = Field(primary_key=True)
    engagement_id: str = Field(index=True)  # EVID-01: mandatory, indexed on every row
    evidence_type: str = Field(index=True)
    review_status: str = Field(index=True)
    item_json: str  # canonical serialized EvidenceItem (the durable contract)


class EvidenceStore:
    """A per-engagement evidence store bound to a single engagement's sqlite file."""

    def __init__(self, db_path: Path, engagement_id: str) -> None:
        self._engagement_id = engagement_id
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._engine: Engine = create_engine(f"sqlite:///{db_path}")
        SQLModel.metadata.create_all(self._engine)

    def save_item(self, item: EvidenceItem) -> EvidenceItem:
        """Persist (insert or replace) an EvidenceItem. engagement_id must match the store."""
        self._assert_scope(item.engagement_id)
        row = EvidenceRow(
            id=item.id,
            engagement_id=item.engagement_id,
            evidence_type=item.evidence_type,
            review_status=str(item.review_status),
            item_json=item.model_dump_json(),
        )
        with Session(self._engine) as session:
            session.merge(row)  # insert or replace by primary key
            session.commit()
        return item

    def update_item(self, item: EvidenceItem) -> EvidenceItem:
        """Overwrite an existing item (same id). Alias of save_item's upsert semantics."""
        return self.save_item(item)

    def get_item(self, item_id: str, engagement_id: str) -> EvidenceItem | None:
        """Fetch one item, scoped to engagement_id (EVID-01: no cross-engagement read)."""
        self._assert_scope(engagement_id)
        with Session(self._engine) as session:
            row = session.get(EvidenceRow, item_id)
            if row is None or row.engagement_id != engagement_id:
                return None
            return EvidenceItem.model_validate_json(row.item_json)

    def query_items(
        self, engagement_id: str, review_status: ReviewStatus | None = None
    ) -> list[EvidenceItem]:
        """List items for an engagement (EVID-01). engagement_id is mandatory."""
        self._assert_scope(engagement_id)
        stmt = select(EvidenceRow).where(EvidenceRow.engagement_id == engagement_id)
        if review_status is not None:
            stmt = stmt.where(EvidenceRow.review_status == str(review_status))
        with Session(self._engine) as session:
            rows = session.exec(stmt).all()
        return [EvidenceItem.model_validate_json(r.item_json) for r in rows]

    def raw_engagement_ids(self) -> list[str]:
        """Direct read of the engagement_id column on every row (isolation test hook)."""
        with Session(self._engine) as session:
            return list(session.exec(select(EvidenceRow.engagement_id)).all())

    def _assert_scope(self, engagement_id: str) -> None:
        if engagement_id != self._engagement_id:
            raise ValueError(
                f"store is bound to engagement {self._engagement_id!r}, "
                f"refusing cross-engagement access to {engagement_id!r}"
            )
