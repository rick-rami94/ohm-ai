# Phase 2: Evidence Pipeline - Research

**Researched:** 2026-06-05
**Domain:** Deterministic heterogeneous OT-evidence ingestion + parsing + normalization into a common internal model (Pydantic v2 / SQLModel), strictly local, no LLM reasoning
**Confidence:** HIGH (stack locked in CLAUDE.md and verified on PyPI; parsing patterns verified against official docs; one genuine open decision flagged on Phase 2/3 persistence boundary)

## Summary

Phase 2 is **deterministic plumbing**: turn seven heterogeneous OT evidence types into a single, typed, provenance-rich internal model that downstream LLM agents (Phase 4+) read instead of raw files (EVID-09). No agent reasoning is built here. The phase's whole job is fidelity and honesty: parse what is structured (spreadsheets, ACLs, Nessus XML) with purpose-built deterministic parsers, extract text from documents (policies, interview notes, prior assessments) with Docling/PyMuPDF, and treat anything unreliable (network-diagram topology, ambiguous asset columns) as a **draft the assessor must confirm before it can be used** (EVID-08, EVID-10). The hard rule the roadmap repeats three times: **fail loud, never partial-parse** (EVID-04 unknown dialects).

The stack is fully locked by CLAUDE.md and is not re-litigated here — every package is verified current on PyPI. The research instead details *how to use each library well* and *where the landmines are*. Three landmines dominate: (1) `ciscoconfparse2` does **not** parse FortiGate's `set`/`config` key-value syntax, so a naive "point ciscoconfparse2 at every firewall" approach silently mis-parses FortiGate and must be replaced with a vendor-detect → dialect-adapter → fail-loud design; (2) Docling/OCR extracts diagram *labels* but never *topology edges* (edge-F1 < 0.30 even on frontier VLMs), so EVID-08 must be a label-extraction + human-drawn-graph contract, not an extraction claim; (3) the common internal model must carry **provenance down to the source span** (file + page/row/line + extraction confidence) so Phase 3 traceability and Phase 4 citations have something to anchor to.

**Primary recommendation:** Build the phase as **MVP vertical slices, one evidence type at a time** (ingest → parse → normalize → assessor-correctable → persisted), each slice driven by golden input/output fixtures. Define the common `EvidenceItem` envelope + per-type payload models first (it is the keystone every slice and every later phase reads), then implement slices in risk/value order: assets (EVID-02) → firewall/ACL IR (EVID-04, hardest fail-loud logic) → vuln scans (EVID-05) → documents (EVID-03/06/07) → network-diagram draft (EVID-08). Engagement isolation (EVID-01) and the assessor-correction contract (EVID-10) are cross-cutting and built into the envelope from slice one.

## User Constraints

> No `CONTEXT.md` exists for this phase (standalone `--research-phase 2` run, no prior `/gsd:discuss-phase`). The constraints below are extracted from CLAUDE.md, PROJECT.md, ROADMAP.md, and the orchestrator's phase brief, and carry the same authority as locked decisions. The planner should treat the CLAUDE.md stack as locked and **not re-open library choices**.

### Locked Decisions (from CLAUDE.md / PROJECT.md / ROADMAP)

- **Strictly local processing. No hosted parsing/OCR.** No LlamaParse, no Unstructured Cloud, no hosted OCR, no cloud LLM on client data. Client OT data must never leave the machine. (PROJECT.md core value; CLAUDE.md "What NOT to Use".)
- **Deterministic parsing only in Phase 2. No LLM/agent reasoning.** Nessus/Tenable.ot/Claroty/Dragos exports and ACLs are structured — parse them with deterministic parsers (lxml, pandas, ciscoconfparse2); never feed raw files to an LLM. LLM reasoning is Phase 4+. (ROADMAP split; CLAUDE.md "What NOT to Use".)
- **Document parsing:** Docling (primary, ML table/layout) + PyMuPDF (fast path for clean text). (CLAUDE.md.)
- **OCR:** RapidOCR via Docling; Tesseract fallback. OCR extracts *text*, not topology. (CLAUDE.md, explicit note.)
- **Config/ACL parsing:** ciscoconfparse2 for IOS-style. (CLAUDE.md.)
- **Spreadsheets:** pandas + openpyxl. (CLAUDE.md.)
- **Scanner XML:** lxml / built-in xml. (CLAUDE.md.)
- **Data layer:** Pydantic v2 + SQLite via SQLModel. Same Pydantic models for I/O and persistence. (CLAUDE.md.)
- **Env/tooling:** uv (deps), ruff (lint/format), pytest + pytest-asyncio (tests). (CLAUDE.md.)
- **Firewall/ACL IR must preserve rule order + implicit-deny; unknown dialects fail loudly.** (EVID-04, ROADMAP success criterion 2.)
- **Network-diagram topology is a DRAFT the assessor confirms/corrects before any zones/conduits analysis.** (EVID-08, ROADMAP success criterion 3.)
- **No agent ever reads a raw file** — everything goes through the normalized model. (EVID-09.)
- **Per-engagement isolation** so one client's evidence can never leak into another's. (EVID-01.)

### Claude's Discretion (genuine open decisions for the planner)

- **Exact shape of the common internal model** (envelope + per-type payloads) — proposed concretely below; planner/assessor may adjust field names.
- **Phase 2 ↔ Phase 3 persistence boundary** — where the "parse and normalize" output stops and the "traceability schema" begins. Proposed boundary below; flagged as the one genuine open decision (Open Question 1).
- **Assessor-correction interaction surface for v1** — CLI vs JSON-file-edit vs minimal API. Proposed minimum below (EVID-10).
- **Which firewall dialects to support in v1** — recommend Cisco IOS/ASA + one brace-delimited (Junos or PAN) first; everything else fails loud.
- **Whether Phase 2 does embedding/chunking now or defers to Phase 4.** Recommend Phase 2 produces normalized text + structure only; chunking/embedding into LanceDB is a Phase 4 (RAG) concern. (Open Question 2.)

### Deferred Ideas (OUT OF SCOPE for Phase 2)

- Automated network-diagram topology extraction without human confirmation (EVIDX-01, v2).
- Automated 62443-3-2 zone/conduit derivation from topology + config (EVIDX-02, v2).
- Asset deduplication / entity resolution across sources — FEATURES.md lists it as part of the eventual pipeline, but it is *consolidation* logic that belongs to zone-modeling (Phase 4+), not raw normalization. Phase 2 normalizes each source faithfully; it does not merge identities. (Confirm with planner.)
- RAG indexing, chunking, embedding, reranking — Phase 4 (RAG-01).
- Any conformance judgment, scoring, or finding generation — Phase 4+.
- Web UI for review/correction — Phase 9. Phase 2 builds only the backend contract the UI will later drive.

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| EVID-01 | Engagement isolates one client's evidence/outputs from all others | Per-engagement directory layout + `engagement_id` namespacing on every model and on the SQLite/LanceDB stores (see "Engagement Isolation" + Pattern 5). |
| EVID-02 | Ingest asset inventories (spreadsheet/CSV) → normalized asset model | pandas + openpyxl read; column-mapping draft + assessor confirmation (`ColumnMapping` contract); `Asset` payload model. |
| EVID-03 | Ingest interview notes (text/doc) | PyMuPDF fast path for clean text; Docling for DOCX/structured; `DocumentEvidence` payload with page/paragraph spans. |
| EVID-04 | Ingest firewall/ACL configs, parse DETERMINISTICALLY (vendor-aware, preserve order + implicit-deny, fail loud on unknown) | Vendor-detect → ciscoconfparse2 (IOS/brace) adapter → `FirewallRuleIR` with explicit `rule_index` + synthesized `implicit_deny` terminal rule; `UnknownDialectError` fail-loud. See Pattern 2 + Pitfall 1/2. |
| EVID-05 | Ingest vuln scans (Nessus / Tenable.ot / Claroty / Dragos) | lxml for Nessus v2 `.nessus` XML (Report→ReportHost→ReportItem); pandas for Tenable.ot/Claroty/Dragos CSV/JSON; `VulnFinding` payload. Format-detect + fail loud on unrecognized schema. |
| EVID-06 | Ingest policy & procedure docs (PDF/doc) | Docling (tables/layout) or PyMuPDF (clean text); `DocumentEvidence` payload. |
| EVID-07 | Ingest prior assessment reports | Same document path as EVID-06; `DocumentEvidence` with `evidence_subtype="prior_assessment"`. |
| EVID-08 | Assisted network-diagram extraction; assessor confirmation REQUIRED before topology used | RapidOCR/Docling extracts *labels only*; `TopologyDraft` model with `status` gate (`draft`/`confirmed`); analysis blocked until `confirmed`. See Pattern 4 + Pitfall 3. |
| EVID-09 | All evidence normalized into common internal model; no agent reads raw files | `EvidenceItem` envelope is the single read surface; raw files stored as blobs referenced by id, never passed to agents. See "Common Internal Model". |
| EVID-10 | Assessor reviews/corrects normalized data before assessment runs | `review_status` field per `EvidenceItem` (`unreviewed`/`corrected`/`confirmed`); correction contract (column mapping, topology confirm) as backend API/CLI surface. See Pattern 6. |

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Raw file intake + blob storage | Backend / Filesystem | — | Files land on local disk under an engagement namespace; never leave the machine. |
| Spreadsheet/CSV parsing (EVID-02) | Backend (deterministic) | — | pandas/openpyxl; pure Python, no LLM. |
| Firewall/ACL parsing → IR (EVID-04) | Backend (deterministic) | — | ciscoconfparse2 + dialect adapters; security-critical, must be deterministic + fail-loud. |
| Vuln-scan parsing (EVID-05) | Backend (deterministic) | — | lxml/pandas; structured exports, never LLM. |
| Document text/structure extraction (EVID-03/06/07) | Backend (deterministic ML) | — | Docling/PyMuPDF run locally; produce text + spans, no reasoning. |
| Diagram label extraction (EVID-08) | Backend (deterministic OCR) | Human (assessor) | OCR gets labels; the assessor supplies the graph. Topology is a human-owned artifact. |
| Column-mapping correction (EVID-10) | Backend contract | Human (assessor) | Backend proposes mapping; assessor confirms via API/CLI; Phase 9 UI drives it later. |
| Topology confirmation gate (EVID-08) | Backend state machine | Human (assessor) | `status` flag enforced in code blocks downstream analysis until confirmed. |
| Engagement isolation (EVID-01) | Backend / Storage | — | Directory + namespace + `engagement_id` FK on every record. |
| Normalized-model persistence | Backend / SQLite (Phase 3) | — | Phase 2 defines the models; Phase 3 owns the durable traceability schema (boundary flagged below). |

## Standard Stack

> Locked in CLAUDE.md. Versions below verified current on PyPI on 2026-06-05. **Do not re-litigate choices** — this table documents the verified versions and the *role each plays in Phase 2*.

### Core
| Library | Version (verified PyPI 2026-06-05) | Purpose in Phase 2 | Why Standard |
|---------|------------------------------------|--------------------|--------------|
| docling | 2.97.0 (2026-06-03) | PDF/DOCX/image parse with table+layout for policies, prior assessments, diagram OCR | Best local single-engine table/layout extractor; fully offline `[VERIFIED: PyPI]` |
| pymupdf | 1.27.2.3 (2026-04-24) | Fast text extraction for clean, text-based PDFs (interview notes, simple policies) | ~0.01s/page; skip Docling's ML pipeline when not needed. **AGPL-3.0** — fine for internal non-distributed use `[VERIFIED: PyPI]` |
| ciscoconfparse2 | 0.9.18 (2026-05-17) | Hierarchical parse of Cisco IOS-style + brace-delimited (Junos/PAN/F5) ACL/firewall configs | Purpose-built; far more reliable than regex for ACL/zone analysis `[VERIFIED: PyPI]` |
| pandas | 3.0.3 (2026-05-11) | Tabular normalization of asset inventories + CSV/JSON vuln exports | Standard tabular workhorse `[VERIFIED: PyPI]` |
| openpyxl | 3.1.5 (2024-06-28) | `.xlsx` engine behind pandas; raw cell/sheet access for provenance (row/col spans) | The xlsx reader pandas delegates to `[VERIFIED: PyPI]` |
| lxml | 6.1.1 (2026-05-18) | Parse Nessus v2 `.nessus` XML (Report→ReportHost→ReportItem) | Fast, robust XML; use with defusedxml hardening (see Security) `[VERIFIED: PyPI]` |
| sqlmodel | 0.0.38 (2026-04-02) | Pydantic v2 models that double as SQLite ORM tables for persistence | One model for I/O and storage; matches local-first `[VERIFIED: PyPI]` |
| pydantic | 2.13.4 (2026-05-06) | The common internal model (envelope + payloads), validation, provenance types | Type-safe normalized model is the keystone `[VERIFIED: PyPI]` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| rapidocr-onnxruntime | 1.4.4 (2025-01-17) | Local OCR engine for diagram labels / scanned docs (via Docling or standalone) | EVID-08 label extraction; scanned policy PDFs. Note: older release date — pin and pre-cache models `[VERIFIED: PyPI]` |
| defusedxml | 0.7.1 (2021-03-08) | XML-bomb / XXE hardening wrapper for Nessus XML parsing | **Required** for parsing untrusted client XML (see Security). Stable, intentionally low-churn `[VERIFIED: PyPI]` |
| python-dateutil | 2.9.0.post0 | Robust parsing of heterogeneous date strings in scan exports / inventories | When normalizing `last_seen` / scan timestamps across vendor formats `[ASSUMED — common choice, confirm need]` |
| pytest + pytest-asyncio | latest (dev) | Golden-fixture + fail-loud tests per parser | Every slice (see Validation Architecture) `[VERIFIED: CLAUDE.md]` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| ciscoconfparse2 (FortiGate) | custom `fortigate` adapter (regex/peg over `config`/`set`/`next`/`end`) | ciscoconfparse2 does **not** parse FortiGate key-value syntax. v1 should **fail loud** on FortiGate, not partial-parse. Build a dedicated adapter only when a real engagement needs it. |
| Docling | PyMuPDF alone | PyMuPDF is faster but loses table structure — bad for asset tables embedded in PDFs and for policy docs with tables. Use Docling when structure matters, PyMuPDF for clean prose. |
| lxml | stdlib `xml.etree` | Both work for Nessus; lxml is faster and CLAUDE.md-blessed. Either way, harden with defusedxml. |
| RapidOCR | Tesseract (pytesseract) | RapidOCR integrates with Docling and needs no system binary; Tesseract is the documented fallback. Neither extracts topology. |

**Installation:**
```bash
uv add docling pymupdf ciscoconfparse2 pandas openpyxl lxml sqlmodel pydantic defusedxml python-dateutil
uv add rapidocr-onnxruntime          # OCR (or: system tesseract + pytesseract)
uv add --dev ruff pytest pytest-asyncio
```

**Version verification:** all core packages confirmed via `https://pypi.org/pypi/<pkg>/json` on 2026-06-05 (versions + release dates in the table above). RapidOCR's last release (2025-01-17) is older than the others — pin it explicitly and pre-cache its ONNX models for offline/air-gapped use.

## Package Legitimacy Audit

> Phase installs external packages. Package Legitimacy Gate run 2026-06-05: `slopcheck 0.6.1` scanned all 9 packages → **9 OK**. All packages are also the prescriptive stack locked in CLAUDE.md (authoritative project source). Ecosystem = PyPI (correct registry for a Python phase).

| Package | Registry | Version | Released | slopcheck | Disposition |
|---------|----------|---------|----------|-----------|-------------|
| docling | PyPI | 2.97.0 | 2026-06-03 | [OK] | Approved |
| pymupdf | PyPI | 1.27.2.3 | 2026-04-24 | [OK] | Approved (AGPL note) |
| ciscoconfparse2 | PyPI | 0.9.18 | 2026-05-17 | [OK] | Approved |
| pandas | PyPI | 3.0.3 | 2026-05-11 | [OK] | Approved |
| openpyxl | PyPI | 3.1.5 | 2024-06-28 | [OK] | Approved |
| lxml | PyPI | 6.1.1 | 2026-05-18 | [OK] | Approved |
| rapidocr-onnxruntime | PyPI | 1.4.4 | 2025-01-17 | [OK] | Approved (pin + pre-cache models) |
| sqlmodel | PyPI | 0.0.38 | 2026-04-02 | [OK] | Approved |
| defusedxml | PyPI | 0.7.1 | 2021-03-08 | [OK] | Approved (intentionally stable) |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none
**Postinstall script check:** Python packages; no npm postinstall vector. `pymupdf` and `rapidocr-onnxruntime` ship binary wheels (PyMuPDF/MuPDF native, ONNX runtime) — install from PyPI wheels only; do not build from untrusted source mirrors.

## Architecture Patterns

### System Architecture Diagram

```
[Assessor drops evidence files into an engagement]
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  INGEST (EVID-01 isolation)                                   │
│  • register raw file under engagements/<eid>/raw/             │
│  • compute sha256, store blob, create EvidenceItem(envelope)  │
│  • detect evidence_type (extension + content sniff)           │
└───────────────┬─────────────────────────────────────────────┘
                │ routes by evidence_type (fail loud if unknown)
   ┌────────────┼─────────────┬──────────────┬─────────────────┐
   ▼            ▼             ▼              ▼                 ▼
┌───────┐  ┌─────────┐  ┌──────────┐  ┌────────────┐  ┌──────────────┐
│ASSETS │  │FIREWALL │  │ VULN     │  │ DOCUMENTS  │  │ NETWORK      │
│xlsx/  │  │/ACL     │  │ SCANS    │  │ notes/     │  │ DIAGRAM      │
│csv    │  │configs  │  │.nessus/  │  │ policy/    │  │ (image/pdf)  │
│       │  │         │  │csv/json  │  │ prior      │  │              │
│pandas │  │vendor-  │  │lxml /    │  │Docling /   │  │RapidOCR/     │
│+      │  │detect → │  │pandas    │  │PyMuPDF     │  │Docling       │
│openpyxl  │adapter →│  │+ format- │  │            │  │(LABELS ONLY) │
│       │  │IR       │  │detect    │  │            │  │              │
└───┬───┘  └────┬────┘  └────┬─────┘  └─────┬──────┘  └──────┬───────┘
    │ column    │ FirewallRuleIR │ VulnFinding │ DocumentEvid  │ TopologyDraft
    │ mapping   │ (order +       │             │ (page/para    │ (status=draft)
    │ draft     │ implicit-deny) │             │  spans)       │
    ▼           ▼                ▼             ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│  NORMALIZE → EvidenceItem(envelope + typed payload + PROVENANCE)│
│  every record carries: engagement_id, source_file_id,         │
│  span (page/row/line), extraction_confidence, parser+version  │
└───────────────┬─────────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────┐
│  ASSESSOR REVIEW/CORRECTION GATE (EVID-10, EVID-08)           │
│  review_status: unreviewed → corrected → confirmed            │
│  • confirm/fix column mapping  • confirm/correct topology     │
│  analysis is BLOCKED on any item not in {corrected,confirmed} │
└───────────────┬─────────────────────────────────────────────┘
                │ (Phase 3 persists durable traceability schema)
                ▼
        [Phase 4+ agents read normalized EvidenceItems ONLY]
```

### Common Internal Model (the keystone — EVID-09)

The model is an **envelope + typed payload** design. Every ingested artifact becomes one or more `EvidenceItem`s sharing a common envelope (provenance, engagement, review state); the `payload` is a discriminated union of per-type models. This is what every downstream phase reads.

```python
# Source pattern: Pydantic v2 discriminated unions + SQLModel persistence (CLAUDE.md stack)
from __future__ import annotations
from enum import Enum
from typing import Literal, Annotated
from datetime import datetime
from pydantic import BaseModel, Field

# ---- provenance: the citation anchor for Phase 3 traceability + Phase 4 citations ----
class SourceSpan(BaseModel):
    source_file_id: str                 # FK to the stored raw blob
    page: int | None = None             # PDF page (1-based) where applicable
    row: int | None = None              # spreadsheet row (1-based)
    col: str | None = None              # spreadsheet column label
    line_start: int | None = None       # config/text line span
    line_end: int | None = None
    char_start: int | None = None       # fine-grained text offset (optional)
    char_end: int | None = None

class Provenance(BaseModel):
    span: SourceSpan
    parser: str                         # e.g. "ciscoconfparse2", "lxml-nessus-v2"
    parser_version: str                 # pinned version string for reproducibility
    extraction_confidence: float = 1.0  # 1.0 for deterministic parse; <1.0 for OCR/heuristic
    extracted_at: datetime

class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"           # parsed, not yet seen by assessor
    CORRECTED  = "corrected"            # assessor edited (e.g. column remap)
    CONFIRMED  = "confirmed"            # assessor explicitly signed off (required for topology)
    REJECTED   = "rejected"            # assessor discarded this item

# ---- per-type payloads (discriminated by `kind`) ----
class Asset(BaseModel):
    kind: Literal["asset"] = "asset"
    name: str | None = None
    ip: str | None = None
    asset_type: str | None = None       # PLC, HMI, switch, ...
    vendor: str | None = None
    zone: str | None = None             # assessor-assigned, optional in Phase 2
    purdue_level: int | None = None
    criticality: str | None = None
    raw_row: dict[str, str]             # verbatim source row for audit

class FirewallRuleIR(BaseModel):
    kind: Literal["firewall_rule"] = "firewall_rule"
    rule_index: int                     # ORDER IS LOAD-BEARING (EVID-04)
    vendor: str                         # detected dialect
    action: Literal["permit", "deny", "drop", "reject"]
    src: str | None = None
    dst: str | None = None
    src_port: str | None = None
    dst_port: str | None = None
    protocol: str | None = None
    src_zone: str | None = None
    dst_zone: str | None = None
    is_implicit: bool = False           # True for the synthesized terminal implicit-deny
    raw_text: str                       # verbatim config fragment

class VulnFinding(BaseModel):
    kind: Literal["vuln"] = "vuln"
    plugin_id: str | None = None        # Nessus pluginID
    name: str
    severity: str                       # normalized: info/low/medium/high/critical
    cve: list[str] = Field(default_factory=list)
    cvss_base: float | None = None
    host_ip: str | None = None
    port: str | None = None
    source_tool: Literal["nessus", "tenable_ot", "claroty", "dragos"]
    raw: dict                           # verbatim parsed record

class DocumentEvidence(BaseModel):
    kind: Literal["document"] = "document"
    evidence_subtype: Literal["interview_notes", "policy", "prior_assessment"]
    text: str                           # normalized extracted text
    # structure preserved as a list of (page, paragraph_index, text) for span citations
    blocks: list[dict] = Field(default_factory=list)

class TopologyDraft(BaseModel):
    kind: Literal["topology"] = "topology"
    status: Literal["draft", "confirmed"] = "draft"   # GATE (EVID-08)
    labels: list[str] = Field(default_factory=list)   # OCR-extracted node labels ONLY
    nodes: list[dict] = Field(default_factory=list)   # assessor-supplied/confirmed
    edges: list[dict] = Field(default_factory=list)   # assessor-supplied/confirmed (NOT OCR)

EvidencePayload = Annotated[
    Asset | FirewallRuleIR | VulnFinding | DocumentEvidence | TopologyDraft,
    Field(discriminator="kind"),
]

# ---- the envelope every agent reads (EVID-09) ----
class EvidenceItem(BaseModel):
    id: str
    engagement_id: str                  # EVID-01 isolation key (on EVERY record)
    evidence_type: str                  # asset_inventory / firewall_config / vuln_scan / document / diagram
    payload: EvidencePayload
    provenance: Provenance
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
```

**Provenance is the load-bearing design choice.** Phase 3 builds the traceability schema (`finding → evidence span → clause → score`); Phase 4 emits citations that must point at a real span. If Phase 2 does not record `SourceSpan` per record, Phase 3/4 have nothing to anchor to and traceability becomes impossible to retrofit (PITFALLS Pitfall 9). Record the span at parse time, always.

### Pattern 2: Vendor-detect → dialect-adapter → IR → synthesized implicit-deny (EVID-04)

**What:** Never point one parser at every firewall config. Detect vendor first, dispatch to a dialect adapter, emit the vendor-agnostic `FirewallRuleIR` preserving `rule_index`, and append a synthesized terminal `implicit_deny` rule. Unknown dialect → raise, do not partial-parse.

**When to use:** EVID-04, always.

```python
# Source: ciscoconfparse2 supports IOS-style + brace-delimited (Junos/PAN/F5) via syntax=
#         (https://www.pennington.net/py/ciscoconfparse2/intro.html, verified 2026-06-05)
#         It does NOT parse FortiGate set/config key-value syntax → fail loud.
from ciscoconfparse2 import CiscoConfParse

class UnknownDialectError(Exception):
    """Raised when no adapter confidently claims a config. NEVER partial-parse."""

def detect_vendor(text: str) -> str:
    head = text[:4000]
    if "config firewall policy" in head or "\nset " in head:   # FortiGate signature
        return "fortigate"                                     # → no adapter in v1 → fail loud
    if head.lstrip().startswith("set ") and "}" not in head[:200]:
        return "junos-set"
    if "{" in head and "security-zone" in head:
        return "junos-brace"
    if "access-list" in head or "object network" in head:
        return "cisco-asa"
    if "ip access-list" in head or head.strip().startswith("!"):
        return "cisco-ios"
    raise UnknownDialectError("Could not confidently detect firewall vendor")

ADAPTERS = {"cisco-ios": parse_ios, "cisco-asa": parse_asa, "junos-brace": parse_junos}

def parse_firewall(text: str) -> list[FirewallRuleIR]:
    vendor = detect_vendor(text)            # raises on unknown
    if vendor not in ADAPTERS:              # e.g. fortigate detected but unsupported in v1
        raise UnknownDialectError(f"Dialect '{vendor}' detected but not supported. Refusing to partial-parse.")
    rules = ADAPTERS[vendor](text)          # each adapter sets rule_index in source order
    rules.append(FirewallRuleIR(            # implicit-deny is load-bearing for segmentation findings
        kind="firewall_rule", rule_index=len(rules), vendor=vendor,
        action="deny", is_implicit=True, raw_text="<implicit deny-all>",
    ))
    return rules
```

**Key points:** `rule_index` preserves order (shadowing/precedence analysis in Phase 4 depends on it). The synthesized `implicit_deny` makes the default-deny explicit in the IR so a downstream agent can reason about "what is NOT permitted." Detection is signature-based and conservative — when in doubt, raise.

### Pattern 3: Format-detect for vuln scans (EVID-05)

**What:** Nessus `.nessus` is XML (Report→ReportHost→ReportItem with `pluginID`, `severity`, `cve`, `cvss_base_score`, and `HostProperties` host-ip/operating-system tags). Tenable.ot / Claroty / Dragos exports are typically CSV or JSON with vendor-specific columns. Detect the format, dispatch, normalize severity to a common scale, fail loud on an unrecognized schema.

```python
# Source: Nessus v2 file format (https://docs.tenable.com/quick-reference/nessus-file-format/),
#         structure verified 2026-06-05. Harden with defusedxml (untrusted client XML).
from defusedxml.lxml import parse as safe_parse   # XXE/billion-laughs safe

def parse_nessus(path: str) -> list[VulnFinding]:
    tree = safe_parse(path)
    out = []
    for host in tree.iterfind(".//ReportHost"):
        host_ip = host.findtext("./HostProperties/tag[@name='host-ip']")
        for item in host.iterfind("./ReportItem"):
            out.append(VulnFinding(
                kind="vuln", source_tool="nessus",
                plugin_id=item.get("pluginID"),
                name=item.get("pluginName", ""),
                severity=normalize_severity(item.findtext("severity")),
                cve=[e.text for e in item.iterfind("cve") if e.text],
                cvss_base=_float(item.findtext("cvss_base_score")),
                host_ip=host_ip, port=item.get("port"),
                raw={...},   # keep verbatim for audit
            ))
    return out
```

For CSV exports (Tenable.ot/Claroty/Dragos): read with `pandas.read_csv`, assert the expected column set per tool, normalize, and **raise on missing/unknown columns** rather than guessing (same fail-loud discipline as EVID-04). Treat each tool's column schema as a fixture you pin and test against.

### Pattern 4: Diagram = labels-only + human-owned topology (EVID-08)

**What:** OCR (RapidOCR/Docling) extracts text *labels* from a network diagram image/PDF. It does **not** and **cannot** reliably extract the connection graph (edge-F1 < 0.30 even on frontier VLMs; PITFALLS Pitfall 7; Docling confirmed to do OCR text only, no relationship/graph extraction). The contract is: produce a `TopologyDraft(status="draft")` containing only `labels`; the assessor supplies/corrects `nodes` and `edges`; analysis is blocked until `status="confirmed"`.

```python
# OCR yields labels; the GRAPH is a human artifact. Do not let OCR invent edges.
def extract_diagram(path: str) -> TopologyDraft:
    labels = run_rapidocr(path)                       # list[str] of detected text
    return TopologyDraft(kind="topology", status="draft", labels=labels)

def require_confirmed_topology(item: EvidenceItem) -> None:
    if item.payload.kind == "topology" and item.payload.status != "confirmed":
        raise TopologyNotConfirmedError(
            "Zones/conduits analysis is blocked until the assessor confirms the topology.")
```

**If a structured source exists (Visio `.vsdx`, drawio XML), parse it directly** — connector/shape XML gives real edges far more reliably than any image extraction. Only fall back to OCR-labels-only for flat images/PDFs.

### Pattern 5: Engagement isolation (EVID-01)

**What:** Per-engagement directory + namespace + an `engagement_id` foreign key on every model and every store. One client's evidence can never appear in another's query.

```
engagements/
└── <engagement_id>/                # opaque id (uuid or slug), never client-name-as-path-only
    ├── raw/                        # original uploaded blobs (sha256-addressed)
    ├── evidence.sqlite             # SQLModel store, all rows carry engagement_id
    └── manifest.json               # engagement metadata, client label, created_at
```

Every query API takes `engagement_id` as a mandatory parameter; there is no "all engagements" read path in normal operation. This is consistent with Phase 3's per-engagement namespacing of SQLite + LanceDB.

### Pattern 6: Assessor review/correction as backend contract (EVID-10), not UI

**What:** Model the correction step as a backend API/CLI surface that Phase 9's UI will later drive. Minimum v1 surface:

- `list_unreviewed(engagement_id) -> list[EvidenceItem]`
- `get_column_mapping(evidence_item_id) -> ColumnMapping` (auto-proposed)
- `set_column_mapping(evidence_item_id, mapping) -> EvidenceItem` (re-normalizes, sets `review_status=corrected`)
- `confirm_item(evidence_item_id) -> EvidenceItem` (sets `confirmed`; required for topology)
- `reject_item(evidence_item_id) -> EvidenceItem`

```python
class ColumnMapping(BaseModel):
    # maps normalized Asset fields → detected source column headers
    name: str | None; ip: str | None; asset_type: str | None
    zone: str | None; criticality: str | None
    unmapped_columns: list[str]          # surfaced so nothing is silently dropped
```

For v1 the surface can be a thin CLI + JSON-file round-trip (export proposed mapping → assessor edits JSON → re-import), OR a few FastAPI endpoints. Either way the *contract* (the function signatures + `ColumnMapping`) is the durable artifact; the UI is a later skin. Recommend FastAPI endpoints so Phase 9 wires HTMX directly to them.

### Recommended Project Structure
```
ohm_ai/
├── evidence/
│   ├── model.py            # EvidenceItem envelope + payload union + Provenance (the keystone)
│   ├── ingest.py           # register raw file, sha256, engagement namespacing, type-detect
│   ├── isolation.py        # engagement directory + namespace helpers (EVID-01)
│   ├── review.py           # assessor correction contract (EVID-10): mapping/confirm/reject
│   ├── parsers/
│   │   ├── assets.py       # pandas/openpyxl + ColumnMapping (EVID-02)
│   │   ├── firewall/
│   │   │   ├── detect.py   # vendor detection (fail loud)
│   │   │   ├── ios.py      # ciscoconfparse2 IOS/ASA adapter
│   │   │   ├── junos.py    # brace-delimited adapter
│   │   │   └── ir.py       # FirewallRuleIR + implicit-deny synthesis (EVID-04)
│   │   ├── vuln.py         # lxml Nessus + pandas CSV/JSON, format-detect (EVID-05)
│   │   ├── documents.py    # Docling/PyMuPDF text+spans (EVID-03/06/07)
│   │   └── diagram.py      # RapidOCR labels-only + TopologyDraft gate (EVID-08)
│   └── errors.py           # UnknownDialectError, TopologyNotConfirmedError, UnknownSchemaError
└── tests/
    └── evidence/
        ├── fixtures/       # golden inputs + expected normalized outputs per format
        └── test_*.py       # round-trip + fail-loud assertions (see Validation Architecture)
```

### Anti-Patterns to Avoid
- **One parser for all firewalls.** ciscoconfparse2 silently mis-handles FortiGate. Detect → adapter → fail loud.
- **OCR topology as truth.** Never let extracted edges drive analysis; the assessor owns the graph.
- **Silent column guessing.** Auto-propose a mapping, but surface `unmapped_columns` and require confirmation; never drop a column quietly.
- **try/except that log-and-continue around a parse.** A dropped record is a silent coverage hole. Raise, quarantine, or surface — never swallow.
- **Normalizing away the raw source.** Keep `raw_row` / `raw_text` / `raw` verbatim for audit and reprocessing.
- **Putting `engagement_id` only on the top object.** It must be on every record so no query can cross engagements.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF/DOCX table + layout extraction | Custom PDF text scraper | Docling | Tables, multi-column, reading order are deeply hard; Docling is local + ML-based |
| Fast clean-PDF text | Manual stream parsing | PyMuPDF | Battle-tested, ~0.01s/page |
| Cisco/Junos config hierarchy | Regex over indentation/braces | ciscoconfparse2 | Hierarchy + parent/child queries; regex breaks on real configs |
| Spreadsheet ingest | Manual xlsx/csv reader | pandas + openpyxl | Encodings, types, merged cells, multi-sheet handled |
| Nessus XML | Hand-rolled XML walker | lxml + defusedxml | Speed + XXE/bomb safety on untrusted client XML |
| Discriminated typed records | Dict-of-dicts | Pydantic v2 unions | Validation + provenance + later ORM reuse via SQLModel |
| Severity normalization across tools | Ad-hoc string compares | a single explicit mapping table | One source of truth; testable as a fixture |
| Diagram topology | A clever VLM/OCR edge-extractor | human-confirmed `TopologyDraft` | Edge-F1 < 0.30; it cannot be made reliable in v1 |

**Key insight:** Phase 2's value is *fidelity*. Every place you'd hand-roll, a purpose-built local library does it more correctly and the failure modes are the silent kind that corrupt a signed assessment. Spend the effort on the *normalization model + provenance + fail-loud routing*, not on re-implementing parsers.

## Common Pitfalls

### Pitfall 1: ciscoconfparse2 does not parse FortiGate — silent mis-parse (maps to PITFALLS Pitfall 8)
**What goes wrong:** Pointing ciscoconfparse2 at a FortiGate `config firewall policy` / `set`/`next`/`end` config produces a hierarchy that *looks* parsed but loses rule semantics — wrong access-control findings downstream.
**Why it happens:** ciscoconfparse2 supports Cisco IOS-style + brace-delimited (Junos/PAN/F5) only (verified against official docs 2026-06-05); FortiGate's key-value syntax is neither.
**How to avoid:** Vendor-detect first; if FortiGate (or any unsupported dialect) is detected, raise `UnknownDialectError` — do not partial-parse. Build a dedicated FortiGate adapter only when a real engagement requires it.
**Warning signs:** A firewall config "parsed successfully" but produced zero or nonsensical rules; rule count doesn't match the source.

### Pitfall 2: Dropping rule order or implicit-deny (EVID-04 correctness)
**What goes wrong:** Rules stored as an unordered set, or the default-deny left implicit, breaks segmentation/shadowing analysis in Phase 4.
**Why it happens:** It's tempting to store rules in a dict or to ignore the "nothing else is permitted" default.
**How to avoid:** `rule_index` on every rule in source order; append a synthesized `is_implicit=True` deny-all terminal rule per ACL/policy.
**Warning signs:** Access-control findings that ignore an obvious shadowed rule or implicit deny.

### Pitfall 3: Treating OCR diagram output as topology (EVID-08; PITFALLS Pitfall 7)
**What goes wrong:** OCR returns node labels; if you infer edges from proximity/arrows you get the graph wrong, corrupting zones/conduits analysis.
**Why it happens:** The label list *looks* complete, masking that connections are missing/invented.
**How to avoid:** `TopologyDraft` carries `labels` only from OCR; `nodes`/`edges` are assessor-supplied; `status` gate blocks analysis until `confirmed`. Prefer parsing structured diagram sources (Visio/drawio XML) when available.
**Warning signs:** Extracted edges the assessor didn't draw; topology contradicting firewall/ACL evidence.

### Pitfall 4: XXE / XML-bomb via untrusted client Nessus XML (security)
**What goes wrong:** A malicious or malformed `.nessus` file triggers entity expansion or external-entity fetch during parse.
**Why it happens:** Default lxml/ElementTree parsers resolve entities.
**How to avoid:** Parse all client XML through `defusedxml` (e.g. `defusedxml.lxml.parse`). Disable network access in the parser. (See Security Domain V5.)
**Warning signs:** Parser hangs/OOM on a crafted file; outbound network attempt during XML parse.

### Pitfall 5: Provenance gaps make Phase 3/4 traceability impossible to retrofit (PITFALLS Pitfall 9)
**What goes wrong:** Records normalized without a `SourceSpan`; later, a finding can't cite where evidence came from.
**Why it happens:** Spans feel optional during a "just parse it" sprint.
**How to avoid:** Record `Provenance` (file id + span + parser + version + confidence + timestamp) at parse time for every record. Non-negotiable.
**Warning signs:** An `EvidenceItem` whose origin (page/row/line) can't be reconstructed.

### Pitfall 6: Encoding/locale chaos in CSV and config exports
**What goes wrong:** Non-UTF-8 exports, BOMs, locale decimal separators, or odd line endings corrupt parsed values.
**Why it happens:** Vendor exports vary wildly; assumed-UTF-8 reads silently mojibake.
**How to avoid:** Detect encoding (e.g. `charset-normalizer`, already a transitive dep), normalize line endings, parse dates via `python-dateutil`. Keep `raw` for re-decode.
**Warning signs:** Garbled non-ASCII asset names; off-by-1000 numeric values.

## Code Examples

### Choosing Docling vs PyMuPDF (EVID-03/06/07)
```python
# Source pattern derived from CLAUDE.md guidance + Docling/PyMuPDF official docs.
# PyMuPDF fast path for clean, text-based PDFs (interview notes, simple policies):
import fitz  # PyMuPDF
def extract_text_fast(path: str) -> list[tuple[int, str]]:
    doc = fitz.open(path)
    return [(i + 1, page.get_text("text")) for i, page in enumerate(doc)]  # (page, text)

# Docling when structure/tables matter (policy docs with tables, prior assessments, scanned):
from docling.document_converter import DocumentConverter
def extract_structured(path: str):
    result = DocumentConverter().convert(path)
    return result.document  # rich structure: pages, tables, headings → build blocks[] with spans
```
**Heuristic:** try PyMuPDF first; if the doc has tables/forms/scanned pages or PyMuPDF yields little text, fall back to Docling (which can invoke RapidOCR for scanned content). Record which parser ran in `Provenance.parser`.

### Asset column-mapping draft (EVID-02 / EVID-10)
```python
import pandas as pd
def load_assets(path: str) -> tuple[pd.DataFrame, ColumnMapping]:
    df = pd.read_excel(path) if path.endswith((".xlsx", ".xlsm")) else pd.read_csv(path)
    headers = list(df.columns)
    proposed = propose_mapping(headers)          # fuzzy match headers → Asset fields
    proposed.unmapped_columns = [h for h in headers if h not in proposed.used()]
    return df, proposed                          # assessor confirms/edits before normalization
```

## Runtime State Inventory

> Phase 2 is **greenfield** — there is no existing Ohm AI runtime, no prior data, no deployed services. This is not a rename/refactor/migration phase. Section included for completeness per checklist.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — no prior Ohm AI datastore exists (project at 0% per STATE.md) | none |
| Live service config | None — no deployed services | none |
| OS-registered state | None | none |
| Secrets/env vars | None required by Phase 2 (no external APIs; strictly local) | none |
| Build artifacts | None — fresh `uv` project; first `uv add` creates the lockfile | none |

**Nothing found in any category — verified by STATE.md (project 0%, no code written) and empty repo root (only CLAUDE.md + .planning).**

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| ciscoconfparse (v1) | **ciscoconfparse2** (0.9.18) | v2 is the maintained line | Use v2; v1 is legacy |
| Pydantic v1 | **Pydantic v2** (2.13.4) | locked by CLAUDE.md | Use v2 idioms (`model_validate`, discriminated unions via `Field(discriminator=...)`) |
| Hosted parse/OCR (LlamaParse, Unstructured Cloud) | **Local Docling + PyMuPDF + RapidOCR** | privacy constraint | Mandatory — no hosted anything |
| LLM "read this config/scan" | **Deterministic parsers, parsed records to LLM** | project principle | Phase 2 ships zero LLM parsing |

**Deprecated/outdated:**
- `ciscoconfparse` (v1) — superseded by `ciscoconfparse2`.
- Any cloud document AI — forbidden by privacy constraint.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `python-dateutil` is the right date-normalization helper for heterogeneous scan/inventory timestamps | Standard Stack (Supporting) | Low — swap for stdlib if not needed; not load-bearing |
| A2 | Asset deduplication/entity-resolution belongs to Phase 4+ (zone modeling), not Phase 2 normalization | Deferred Ideas | Medium — if planner wants dedup in Phase 2, scope grows; confirm with assessor |
| A3 | Phase 2 does NOT chunk/embed into LanceDB; that's Phase 4 (RAG) | Discretion / Open Q2 | Medium — affects what "normalized" means and how much Phase 2 builds; confirm boundary |
| A4 | v1 firewall support = Cisco IOS/ASA + one brace-delimited dialect; everything else fails loud | Discretion | Low — explicitly fail-loud, so under-support is safe, not silently wrong |
| A5 | Tenable.ot/Claroty/Dragos exports are CSV/JSON with vendor-specific columns (not a shared schema) | Pattern 3 | Medium — exact columns must be verified against real sample files at implementation; treat as fixtures |
| A6 | The minimum EVID-10 surface is FastAPI endpoints (UI-drivable later), not a UI | Pattern 6 / Discretion | Low — CLI/JSON round-trip is an equally valid v1 minimum |

## Open Questions

1. **Phase 2 ↔ Phase 3 persistence boundary (the one genuine open decision).**
   - What we know: Phase 2 defines the Pydantic/SQLModel models and produces normalized `EvidenceItem`s; Phase 3 owns the durable traceability schema (finding→evidence→clause→score→manifest) + engagement-namespaced SQLite/LanceDB.
   - What's unclear: does Phase 2 persist `EvidenceItem`s to its own `evidence.sqlite` now, or only produce in-memory/JSON normalized output that Phase 3's schema later absorbs?
   - Recommendation: **Phase 2 persists `EvidenceItem`s (with `Provenance`) to a per-engagement SQLite via SQLModel now**, designing the table so Phase 3 can extend it (add finding/score/manifest tables) without migrating evidence rows. This makes each vertical slice independently testable and demoable, and Phase 3 builds *on top of* a real evidence table rather than inventing one. Confirm with planner.

2. **Does Phase 2 chunk/embed for RAG, or stop at normalized text?**
   - What we know: SUMMARY.md's Phase 2 description mentions chunking/embedding into LanceDB; ROADMAP Phase 4 owns RAG-01 (corpus indexing).
   - What's unclear: which phase actually runs the embedder.
   - Recommendation: **Phase 2 stops at normalized text + structure + spans.** Chunking strategy is clause/standards-aware (a RAG concern) and embedding model choice is a Phase 4 decision. Keeping embedding out of Phase 2 keeps it purely deterministic and avoids coupling to the RAG design. Confirm with planner. (This contradicts a line in SUMMARY.md — flag for resolution.)

3. **Real sample files for vuln exports.** Tenable.ot/Claroty/Dragos CSV/JSON column schemas must be verified against actual export samples before the EVID-05 adapters are final. Recommendation: gather one real (or sanitized) sample per tool during planning; treat each as a golden fixture.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Everything | ✓ | 3.14.3 | — |
| uv | Dep management | ✓ | 0.10.8 | pip |
| All PyPI packages | All parsers | ✓ (verified on PyPI) | see Standard Stack | — |
| RapidOCR ONNX models | EVID-08 diagram OCR | ✗ (download on first use) | 1.4.4 | Tesseract; pre-cache for air-gapped |
| Docling ML models | EVID-03/06/07 structured parse | ✗ (download on first use) | bundled w/ 2.97.0 | PyMuPDF text-only for clean PDFs |
| Tesseract (system binary) | OCR fallback | unknown (not probed) | — | RapidOCR is primary; Tesseract optional |

**Missing dependencies with no fallback:** none — every required capability has a local path.
**Missing dependencies with fallback:**
- RapidOCR/Docling ML models download on first run. **Pre-cache them on the assessor machine** (privacy + air-gap). Document the one-time online cache step; thereafter fully offline.

## Validation Architecture

> `workflow.nyquist_validation` is `true` in config — section required.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest + pytest-asyncio (CLAUDE.md dev tooling) |
| Config file | none yet — create `pyproject.toml [tool.pytest.ini_options]` in Wave 0 |
| Quick run command | `uv run pytest tests/evidence/ -x -q` |
| Full suite command | `uv run pytest -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| EVID-01 | Query with engagement A never returns engagement B's items | unit | `pytest tests/evidence/test_isolation.py -x` | ❌ Wave 0 |
| EVID-02 | Golden xlsx/csv → expected normalized Assets; column remap re-normalizes | unit | `pytest tests/evidence/test_assets.py -x` | ❌ Wave 0 |
| EVID-03 | Golden note doc → expected text + page/para spans | unit | `pytest tests/evidence/test_documents.py::test_notes -x` | ❌ Wave 0 |
| EVID-04 | Golden IOS/ASA/Junos config → IR with correct order + synthesized implicit-deny | unit | `pytest tests/evidence/test_firewall.py -x` | ❌ Wave 0 |
| EVID-04 | FortiGate / garbage config → raises `UnknownDialectError` (FAIL LOUD) | unit | `pytest tests/evidence/test_firewall.py::test_fail_loud -x` | ❌ Wave 0 |
| EVID-05 | Golden `.nessus` → expected VulnFindings; unknown CSV schema → raises | unit | `pytest tests/evidence/test_vuln.py -x` | ❌ Wave 0 |
| EVID-05 | XXE/bomb crafted XML → safely rejected (defusedxml) | unit | `pytest tests/evidence/test_vuln.py::test_xxe_safe -x` | ❌ Wave 0 |
| EVID-06/07 | Golden policy/prior-assessment PDF → text + spans | unit | `pytest tests/evidence/test_documents.py -x` | ❌ Wave 0 |
| EVID-08 | Diagram → TopologyDraft(status="draft") with labels only; analysis blocked until confirmed | unit | `pytest tests/evidence/test_diagram.py -x` | ❌ Wave 0 |
| EVID-09 | Every parser emits a valid `EvidenceItem` with full `Provenance` | unit | `pytest tests/evidence/test_model.py -x` | ❌ Wave 0 |
| EVID-10 | set_column_mapping/confirm_item transition review_status correctly; nothing silently dropped | unit | `pytest tests/evidence/test_review.py -x` | ❌ Wave 0 |

**Core validation patterns (deterministic — ideal for golden fixtures):**
- **Golden input/output fixtures per format:** `fixtures/<type>/input.*` + `expected.json`; parse → assert structural equality. Deterministic parsers make this exact, not fuzzy.
- **Round-trip assertions:** `EvidenceItem.model_validate(item.model_dump()) == item` (model stability); for firewall IR, assert `rule_index` is contiguous and the last rule is `is_implicit=True`.
- **Fail-loud assertions:** every parser has a negative test feeding a malformed/unknown input and asserting the specific exception (`UnknownDialectError`, `UnknownSchemaError`, `TopologyNotConfirmedError`) — **never** a silent empty result.
- **Provenance assertions:** assert every emitted record has a non-null `SourceSpan` and a pinned `parser_version`.
- **Isolation assertion:** seed two engagements, assert cross-engagement queries return disjoint sets.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/evidence/<slice>/ -x -q` (the slice under work)
- **Per wave merge:** `uv run pytest tests/evidence/ -q` (all evidence parsers)
- **Phase gate:** `uv run pytest -q` green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `pyproject.toml` pytest config + `tests/evidence/conftest.py` (shared fixtures: temp engagement dir, sample blobs)
- [ ] `tests/evidence/fixtures/` — golden input+expected per format (assets, firewall x3 dialects, nessus, doc, diagram). **Requires real/sanitized sample files** (esp. Tenable.ot/Claroty/Dragos exports — see Open Question 3).
- [ ] Framework install: `uv add --dev pytest pytest-asyncio`
- [ ] Crafted XXE/bomb XML fixture for the security negative test.

## Security Domain

> `security_enforcement` not set in config → treated as **enabled**. Phase 2 ingests **untrusted client files** (configs, XML, spreadsheets, PDFs, images) — input-handling security is the dominant concern.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single-user local tool; no auth surface in Phase 2 |
| V3 Session Management | no | No sessions in Phase 2 |
| V4 Access Control | yes (data isolation) | Engagement isolation: `engagement_id` on every record + per-engagement store; no cross-engagement read path (EVID-01) |
| V5 Input Validation | **yes (primary)** | Pydantic v2 validation on every parsed record; `defusedxml` for all client XML; encoding detection; fail-loud on malformed input; path-traversal-safe blob storage (sha256-addressed, no client-controlled paths) |
| V6 Cryptography | no | No crypto in Phase 2 (sha256 used only as a content address, not a security control) |
| V12 File Handling | **yes** | Validate file type by content sniff not just extension; store raw blobs outside any executable path; never `eval`/exec parsed content; cap file size; OCR/Docling run offline (no network fetch) |

### Known Threat Patterns for {Python local file-ingestion}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| XXE / XML external entity (malicious `.nessus`) | Information disclosure / DoS | `defusedxml` parser; entities + network disabled |
| Billion-laughs / XML bomb | Denial of service | `defusedxml`; size/expansion limits |
| Zip-bomb / huge xlsx (openpyxl) | Denial of service | Size cap before parse; `read_only=True` streaming for large workbooks |
| Path traversal via uploaded filename | Tampering | sha256-addressed storage; never use client filename as a filesystem path |
| Cross-engagement data leak | Information disclosure | `engagement_id` FK on every record; mandatory engagement scope on every query (EVID-01) |
| Pickle/`eval` deserialization of client data | Elevation of privilege / RCE | Never unpickle/eval client content; only structured parsers; `pandas.read_csv` with no `eval`-y options |
| Network egress during parse (OCR/Docling model fetch on client data) | Information disclosure (privacy violation) | Pre-cache models offline; default-deny egress; verify no parser phones home |
| Sensitive OT data in plaintext logs | Information disclosure | Log evidence **ids + provenance**, never raw evidence content (PITFALLS Security Mistakes) |

## Sources

### Primary (HIGH confidence)
- CLAUDE.md (project prescriptive stack) — locked library + version choices, "What NOT to Use", pitfalls
- `.planning/research/{STACK,ARCHITECTURE,PITFALLS,FEATURES,SUMMARY}.md` — project-level research (verified versions, Pitfalls 7/8/9, common-model rationale)
- PyPI JSON API (`pypi.org/pypi/<pkg>/json`, 2026-06-05) — verified versions: docling 2.97.0, pymupdf 1.27.2.3, ciscoconfparse2 0.9.18, pandas 3.0.3, openpyxl 3.1.5, lxml 6.1.1, rapidocr-onnxruntime 1.4.4, sqlmodel 0.0.38, pydantic 2.13.4, defusedxml 0.7.1
- slopcheck 0.6.1 — all 9 packages `[OK]`
- ciscoconfparse2 official docs — supported syntaxes (IOS-style + brace-delimited Junos/PAN/F5; FortiGate not supported): https://www.pennington.net/py/ciscoconfparse2/intro.html
- Nessus v2 file format (Tenable) — Report→ReportHost→ReportItem, pluginID/severity/cve/cvss, HostProperties: https://docs.tenable.com/quick-reference/nessus-file-format/

### Secondary (MEDIUM confidence)
- ciscoconfparse2 GitHub (multi-vendor: Arista/Cisco/Juniper/Palo Alto/F5) — https://github.com/mpenning/ciscoconfparse2
- Docling OCR behavior (text/labels only, no relationship/graph extraction) — https://github.com/docling-project/docling/issues/2446 ; https://deepwiki.com/docling-project/docling/4.1-ocr-models
- Tenable export file formats — https://developer.tenable.com/docs/export-file-formats

### Tertiary (LOW confidence — validate during implementation)
- Exact column schemas for Tenable.ot / Claroty / Dragos CSV/JSON exports — require real sample files (Open Question 3)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — locked in CLAUDE.md, every version verified on PyPI + slopcheck OK
- Architecture / common model: HIGH — derived from project research + standard Pydantic v2 patterns; the one open boundary (Phase 2/3 persistence) is flagged, not guessed
- Parsing specifics: HIGH for Cisco/Junos (official docs) + Nessus (Tenable docs); MEDIUM for non-Nessus vuln exports (need real samples); HIGH for the fail-loud discipline
- Pitfalls: HIGH — cross-referenced to project PITFALLS.md + verified parser limitations

**Research date:** 2026-06-05
**Valid until:** ~2026-07-05 (stack stable; re-verify ciscoconfparse2 + docling versions if planning slips, both are actively released)

## RESEARCH COMPLETE
