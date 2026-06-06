"""The keystone common internal model (EVID-09).

Every ingested artifact becomes one or more ``EvidenceItem``s sharing a common envelope
(provenance, engagement, review state); the ``payload`` is a discriminated union of
per-type models keyed on ``kind``. This is the single read surface every downstream phase
(traceability in Phase 3, citations + agents in Phase 4) consumes — no agent ever reads a
raw file.

FROZEN CONTRACT: the five Wave-1 evidence-type slices import these types and MUST NOT
modify this module. This plan declares all five payload classes (so the union type-checks);
the parsing logic per payload lives in the slice that owns it.

Provenance is the load-bearing design choice: every record records its ``SourceSpan``
(file + page/row/line) + parser + version + confidence at parse time, so Phase 3/4
traceability and citations have a real anchor (02-RESEARCH Pitfall 5 — non-retrofittable).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field


# ---- provenance: the citation anchor for Phase 3 traceability + Phase 4 citations ----
class SourceSpan(BaseModel):
    """Location of a record within its source file (the citation anchor)."""

    source_file_id: str  # FK to the stored raw blob (sha256-addressed)
    page: int | None = None  # PDF page (1-based) where applicable
    row: int | None = None  # spreadsheet row (1-based)
    col: str | None = None  # spreadsheet column label
    line_start: int | None = None  # config/text line span
    line_end: int | None = None
    char_start: int | None = None  # fine-grained text offset (optional)
    char_end: int | None = None


class Provenance(BaseModel):
    """Who/what/when produced a record, for reproducibility + traceability."""

    span: SourceSpan
    parser: str  # e.g. "ciscoconfparse2", "lxml-nessus-v2"
    # pinned version string for reproducibility; must be non-empty (min_length=1)
    parser_version: str = Field(min_length=1)
    extraction_confidence: float = 1.0  # 1.0 deterministic; <1.0 for OCR/heuristic
    extracted_at: datetime


class ReviewStatus(StrEnum):
    """Assessor review lifecycle for an EvidenceItem (EVID-10)."""

    UNREVIEWED = "unreviewed"  # parsed, not yet seen by assessor
    CORRECTED = "corrected"  # assessor edited (e.g. column remap)
    CONFIRMED = "confirmed"  # assessor explicitly signed off (required for topology)
    REJECTED = "rejected"  # assessor discarded this item


# ---- per-type payloads (discriminated by `kind`) ----
class Asset(BaseModel):
    """Normalized asset-inventory record (EVID-02). Parsing logic lives in the assets slice."""

    kind: Literal["asset"] = "asset"
    name: str | None = None
    ip: str | None = None
    asset_type: str | None = None  # PLC, HMI, switch, ...
    vendor: str | None = None
    zone: str | None = None  # assessor-assigned, optional in Phase 2
    purdue_level: int | None = None
    criticality: str | None = None
    raw_row: dict[str, str] = Field(default_factory=dict)  # verbatim source row for audit


class FirewallRuleIR(BaseModel):
    """Vendor-agnostic firewall/ACL rule IR (EVID-04). Order is load-bearing."""

    kind: Literal["firewall_rule"] = "firewall_rule"
    rule_index: int  # ORDER IS LOAD-BEARING (EVID-04)
    vendor: str  # detected dialect
    action: Literal["permit", "deny", "drop", "reject"]
    src: str | None = None
    dst: str | None = None
    src_port: str | None = None
    dst_port: str | None = None
    protocol: str | None = None
    src_zone: str | None = None
    dst_zone: str | None = None
    is_implicit: bool = False  # True for the synthesized terminal implicit-deny
    raw_text: str = ""  # verbatim config fragment


class VulnFinding(BaseModel):
    """Normalized vulnerability finding (EVID-05). Parsing lives in the vuln slice."""

    kind: Literal["vuln"] = "vuln"
    plugin_id: str | None = None  # Nessus pluginID
    name: str
    severity: str  # normalized: info/low/medium/high/critical
    cve: list[str] = Field(default_factory=list)
    cvss_base: float | None = None
    host_ip: str | None = None
    port: str | None = None
    source_tool: Literal["nessus", "tenable_ot", "claroty", "dragos"]
    raw: dict = Field(default_factory=dict)  # verbatim parsed record


class DocumentEvidence(BaseModel):
    """Extracted text + structure from a document (EVID-03/06/07)."""

    kind: Literal["document"] = "document"
    evidence_subtype: Literal["interview_notes", "policy", "prior_assessment"]
    text: str  # normalized extracted text
    # structure preserved as a list of (page, paragraph_index, text) for span citations
    blocks: list[dict] = Field(default_factory=list)


class TopologyDraft(BaseModel):
    """Network-diagram draft (EVID-08). OCR yields labels only; the graph is human-owned."""

    kind: Literal["topology"] = "topology"
    status: Literal["draft", "confirmed"] = "draft"  # GATE (EVID-08)
    labels: list[str] = Field(default_factory=list)  # OCR-extracted node labels ONLY
    nodes: list[dict] = Field(default_factory=list)  # assessor-supplied/confirmed
    edges: list[dict] = Field(default_factory=list)  # assessor-supplied/confirmed (NOT OCR)


EvidencePayload = Annotated[
    Asset | FirewallRuleIR | VulnFinding | DocumentEvidence | TopologyDraft,
    Field(discriminator="kind"),
]


# ---- the envelope every agent reads (EVID-09) ----
class EvidenceItem(BaseModel):
    """The single read surface every downstream phase consumes (EVID-09)."""

    id: str
    engagement_id: str  # EVID-01 isolation key (on EVERY record)
    # asset_inventory / firewall_config / vuln_scan / document / diagram
    evidence_type: str
    payload: EvidencePayload
    provenance: Provenance
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
