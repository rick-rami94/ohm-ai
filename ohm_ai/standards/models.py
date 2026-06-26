"""SQLModel/Pydantic models for the NIST standards catalog + crosswalk (Phase 01).

One class is both the Pydantic seed-validation schema AND the SQLite table row
(RESEARCH Pattern 1). Three tables: ``requirement``, ``crosswalk_edge``,
``dataset_version``.

Standards basis (ADR-001, NIST re-base): **NIST public-domain only** — NIST CSF 2.0
(function/category/subcategory) and NIST SP 800-53 Rev 5 controls. SP 800-82 Rev 3
expresses OT guidance as *tailoring of 800-53 controls*, so it is modeled as the
``ot_overlay`` flag + authored ``ot_tailoring`` note on 800-53 rows, not a separate
control set. Because everything is NIST public-domain, there is no copyright seam and
no bring-your-own-licensed-copy concept — each row carries an authored rubric paraphrase
plus a public ``source_ref`` citation.

Decisions implemented here:
  D-03  Requirement-level records with rich, framework-specific metadata.
  D-06  Full per-edge provenance lineage (source, source doc version, bridge flag).
  D-09  Per-record ``edition`` + dataset-level ``DatasetVersion`` rows.
  D-11  Many-to-many edges (one row per edge; resolver answers both directions).
  D-13  Typed NIST-OLIR ``relationship`` enum + authored ``rationale`` per edge.
"""

from __future__ import annotations

from enum import StrEnum

from sqlmodel import JSON, Column, Field, SQLModel


class Relationship(StrEnum):
    """Typed crosswalk relationship qualifier — the official NIST OLIR vocabulary (D-13).

    Values come from the NIST OLIR program (NISTIR 8278/8278A) and are what the official
    CSF 2.0 ↔ 800-53 mappings use. ``StrEnum`` (per the project ruff UP042 rule) serializes
    as plain strings, so ``Relationship.equal == "equal"`` holds for SQLite storage.
    """

    equal = "equal"
    subset_of = "subset_of"
    superset_of = "superset_of"
    intersects_with = "intersects_with"
    not_related = "not_related"


class Baseline(StrEnum):
    """NIST SP 800-53B control-baseline membership (low/moderate/high)."""

    low = "low"
    moderate = "moderate"
    high = "high"


class Requirement(SQLModel, table=True):
    """One control/requirement record across the in-scope NIST frameworks (D-03).

    Frameworks: ``CSF`` (CSF 2.0 — function + category + subcategory) and ``SP800-53``
    (SP 800-53 Rev 5 controls — control family + 800-53B baseline + optional 800-82 OT
    overlay tailoring).
    """

    id: int | None = Field(default=None, primary_key=True)

    # Stable identity + provenance metadata (D-03 / D-09).
    control_id: str = Field(index=True)          # e.g. "AC-2", "SC-7", "GV.OC-01", "PR.IR-01"
    framework: str = Field(index=True)           # "CSF" | "SP800-53"
    part: str                                    # human-readable part/section label
    edition: str                                 # e.g. "CSF 2.0", "SP 800-53 Rev 5"

    # Authored assessment rubric (D-02): an authored paraphrase of the control's intent.
    rubric: str = Field(default="")

    # Public NIST source citation (replaces the old copyright seam), e.g.
    # "NIST SP 800-53 Rev 5 §AC-2" or "NIST CSF 2.0 PR.IR-01".
    source_ref: str | None = Field(default=None)

    # Cross-referenced control IDs (D-03), stored as a JSON list.
    cross_refs: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # --- CSF-specific fields (required for CSF rows). ---
    function: str | None = Field(default=None)        # GOVERN/IDENTIFY/PROTECT/...
    category: str | None = Field(default=None)        # CSF category id, e.g. "PR.IR"

    # --- SP 800-53-specific fields. ---
    # control_family: 800-53 family code (AC/AU/CM/CP/IR/SC/SI/PE/PM/RA/CA/...).
    control_family: str | None = Field(default=None)
    # baseline: 800-53B baseline membership (subset of low/moderate/high).
    baseline: list[str] | None = Field(default=None, sa_column=Column(JSON))
    # ot_overlay: SP 800-82 Rev 3 OT overlay touches this control.
    ot_overlay: bool = Field(default=False)
    # ot_tailoring: authored OT tailoring note (800-82), nullable.
    ot_tailoring: str | None = Field(default=None)


class CrosswalkEdge(SQLModel, table=True):
    """One directed-but-queryable-both-ways crosswalk edge (D-06/D-11/D-13).

    Primary edges map a CSF 2.0 subcategory (``source``) onto an SP 800-53 control
    (``target``), sourced from the official NIST OLIR / CSF-2.0 informative-reference
    mappings. The table is symmetric: the resolver answers in both directions.
    """

    id: int | None = Field(default=None, primary_key=True)

    source_id: str = Field(index=True)        # e.g. CSF subcategory "PR.IR-01"
    source_framework: str                     # "CSF" | "SP800-53"
    target_id: str = Field(index=True)        # e.g. 800-53 control "SC-7"
    target_framework: str                     # "SP800-53" | "CSF"

    relationship: Relationship                # NIST OLIR relationship type (D-13)
    rationale: str                            # authored rationale (D-13)

    # Provenance lineage (D-06).
    # source: "OLIR" | "CSF-2.0-informative-reference" | "assessor-authored".
    source: str
    # source_doc_version: version the source element was authored against ("CSF 2.0" | "CSF 1.1").
    source_doc_version: str
    # bridged_from_1_1: true if a CSF-1.1-authored OLIR mapping was bridged up to 2.0.
    bridged_from_1_1: bool = False
    # target_doc_version: target document version, e.g. "Rev 5".
    target_doc_version: str = "Rev 5"


class DatasetVersion(SQLModel, table=True):
    """Dataset-level bumpable version row (D-09)."""

    id: int | None = Field(default=None, primary_key=True)
    dataset: str = Field(index=True)          # "catalog" | "crosswalk"
    version: str                              # semver string, e.g. "0.1.0"
    built_from_seed_hash: str                 # sha256 of the seed inputs (provenance)
