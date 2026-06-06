"""SQLModel/Pydantic models for the standards catalog + crosswalk (Phase 01).

One class is both the Pydantic seed-validation schema AND the SQLite table row
(RESEARCH Pattern 1). Three tables: ``requirement``, ``crosswalk_edge``,
``dataset_version``.

Decisions implemented here:
  D-03  Requirement-level records with rich, framework-specific metadata.
  D-06  Full per-edge provenance lineage (source, original target version, bridge flag).
  D-09  Per-record ``edition`` + dataset-level ``DatasetVersion`` rows.
  D-11  Many-to-many edges (one row per edge; resolver answers both directions).
  D-13  Typed ``relationship`` enum + authored ``rationale`` per edge.

Copyright-safe seam (RESEARCH §Copyright-Safe Boundary): ``verbatim_source_ref`` is a
nullable Phase-4 slot pointing at the assessor's own licensed 62443 copy. It is empty
in Phase 1 — the repo ships ZERO verbatim 62443 text.
"""

from __future__ import annotations

from enum import StrEnum

from sqlmodel import JSON, Column, Field, SQLModel


class Relationship(StrEnum):
    """Typed crosswalk relationship qualifier (D-13).

    ``StrEnum`` (per the project ruff UP042 rule) — values still serialize as plain
    strings, so ``Relationship.equivalent == "equivalent"`` holds for SQLite storage.
    """

    equivalent = "equivalent"
    partial = "partial"
    related = "related"


class Requirement(SQLModel, table=True):
    """One control/requirement record across the four in-scope frameworks (D-03).

    Frameworks: ``62443-3-3`` (SR/RE, SL 1-4 applicability), ``62443-3-2`` (ZCR),
    ``62443-2-1`` (SPE, maturity level), ``CSF`` (function + category).
    """

    id: int | None = Field(default=None, primary_key=True)

    # Stable identity + provenance metadata (D-03 / D-09).
    control_id: str = Field(index=True)          # e.g. "SR 1.1", "ZCR 5", "GV.OC-01"
    framework: str = Field(index=True)           # "62443-3-3" | "62443-3-2" | "62443-2-1" | "CSF"
    part: str                                    # human-readable part/section label
    edition: str                                 # e.g. "62443-3-3:2013", "CSF 2.0"

    # Authored assessment rubric (D-02). Empty/placeholder in the skeleton;
    # Rick authors the real paraphrase in Plan 03. NEVER verbatim 62443 text.
    rubric: str = Field(default="")

    # Cross-referenced clause IDs (D-03), stored as a JSON list.
    cross_refs: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # Framework-specific fields (D-03). Nullable except where the framework requires them.
    sl_applicability: list[int] | None = Field(  # -3-3: SL 1-4 applicability
        default=None, sa_column=Column(JSON)
    )
    function: str | None = Field(default=None)        # CSF: GOVERN/IDENTIFY/... (required for CSF)
    category: str | None = Field(default=None)        # CSF: category id (required for CSF)
    maturity_level: int | None = Field(default=None)  # -2-1: maturity level
    sl_t: int | None = Field(default=None)            # -3-2: target security level (SL-T)

    # Phase-4 bring-your-own-licensed-copy seam (RESEARCH §Copyright-Safe Boundary).
    # Empty in Phase 1; present so Phase 4 needs no schema migration.
    verbatim_source_ref: str | None = Field(default=None)


class CrosswalkEdge(SQLModel, table=True):
    """One directed-but-queryable-both-ways 62443<->CSF crosswalk edge (D-06/D-11/D-13)."""

    id: int | None = Field(default=None, primary_key=True)

    native_id: str = Field(index=True)        # 62443 native id, e.g. "SR 1.1"
    native_framework: str                     # "62443-3-3" | "62443-3-2" | "62443-2-1"
    csf_id: str = Field(index=True)           # CSF 2.0 subcategory id, e.g. "PR.AA-01"

    relationship: Relationship                # equivalent | partial | related (D-13)
    rationale: str                            # authored rationale (D-13)

    # Provenance lineage (D-06).
    source: str                               # "OLIR" | "ISAGCA" | "assessor-authored"
    original_target_version: str              # "CSF 1.1" | "CSF 2.0"
    bridged_from_1_1: bool = False            # true if bridged from a CSF 1.1 OLIR mapping
    csf_version: str = "2.0"                  # final target version (always 2.0 in the catalog)


class DatasetVersion(SQLModel, table=True):
    """Dataset-level bumpable version row (D-09)."""

    id: int | None = Field(default=None, primary_key=True)
    dataset: str = Field(index=True)          # "catalog" | "crosswalk"
    version: str                              # semver string, e.g. "0.1.0"
    built_from_seed_hash: str                 # sha256 of the seed inputs (provenance)
