# Requirements: Ohm AI

**Defined:** 2026-06-05
**Core Value:** Turn raw OT site evidence into a defensible, standards-mapped assessment (scores → report → remediation roadmap) without any client data leaving the assessor's machine.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases. v1 is built on **NIST public-domain standards** (NIST CSF 2.0 + SP 800-53 Rev 5 controls with the SP 800-82 Rev 3 OT overlay, informed by SP 800-30 risk methodology), sequenced by risk: the engine is proven on a network-segmentation/architecture domain (CSF + 800-53/800-82) end-to-end first, then replicated across the remaining assessment domains and CSF functions.

### Standards & Crosswalk (STD)

- [ ] **STD-01**: Tool represents the in-scope NIST control catalogs (NIST CSF 2.0 + SP 800-53 Rev 5, with the SP 800-82 Rev 3 OT overlay flagged per control) as structured data the agents map findings against
- [ ] **STD-02**: Standards content is NIST public-domain; the tool ships an authored/paraphrased requirement rubric per control plus a public NIST source citation (no third-party copyrighted standards text is redistributed)
- [ ] **STD-03**: A versioned **NIST CSF 2.0 ↔ SP 800-53** crosswalk, sourced from the official NIST OLIR / CSF 2.0 informative-reference mappings, is maintained as reference data and resolved in code (not inferred by the model)
- [ ] **STD-04**: Each finding maps to native framework control IDs in both frameworks (CSF subcategory + 800-53 control) wherever a crosswalk entry exists

### Evidence Intake & Normalization (EVID)

- [ ] **EVID-01**: Assessor can create an engagement that isolates one client's evidence and outputs from all others
- [ ] **EVID-02**: Tool ingests asset inventories (spreadsheet/CSV) into a normalized asset model
- [ ] **EVID-03**: Tool ingests interview notes (text/doc)
- [ ] **EVID-04**: Tool ingests firewall/ACL config exports and parses rules deterministically (vendor-aware, preserves rule order and implicit-deny)
- [ ] **EVID-05**: Tool ingests vulnerability scan exports (Nessus / Tenable.ot / Claroty / Dragos)
- [ ] **EVID-06**: Tool ingests policy & procedure documents (PDF/doc)
- [ ] **EVID-07**: Tool ingests prior assessment reports
- [ ] **EVID-08**: Tool performs assisted extraction of network-diagram topology, with assessor confirmation/correction required before the topology is used for analysis
- [ ] **EVID-09**: All ingested evidence is normalized into a common internal model that downstream agents read (no agent reads raw files)
- [ ] **EVID-10**: Assessor can review and correct normalized data (e.g., asset column mapping) before an assessment runs

### Retrieval & Grounding (RAG)

- [ ] **RAG-01**: Standards corpus is indexed into a local vector store for retrieval
- [ ] **RAG-02**: Agent findings are grounded in retrieved standards text (closed-context reasoning, no open-book invention)
- [ ] **RAG-03**: Citations are mechanically verified — the cited clause must exist and quoted text must match a retrieved chunk
- [ ] **RAG-04**: Agents abstain with an explicit "insufficient evidence" verdict rather than fabricating a conformance judgment

### Assessment Agents (ASMT)

- [ ] **ASMT-01**: Assessment is performed by multiple agents organized by assessment domain (network architecture / zones & conduits, access control, asset management, incident response, security program / governance)
- [ ] **ASMT-02**: Domain agents produce structured findings mapped to NIST SP 800-53 Rev 5 controls (with the SP 800-82 Rev 3 OT overlay/tailoring applied)
- [ ] **ASMT-03**: Domain agents produce structured findings mapped to NIST CSF 2.0 subcategories across all six functions
- [ ] **ASMT-04**: Network-segmentation & architecture analysis produces findings mapped to NIST SP 800-82 Rev 3 guidance + CSF PR.IR / PR.AA / ID.AM-03 and the 800-53 SC-7 family (segmentation, conduits/data-flows, boundary protection)
- [ ] **ASMT-05**: Program / governance analysis produces findings mapped to NIST CSF 2.0 GOVERN and the 800-53 PM (program management) family
- [ ] **ASMT-06**: Each finding carries evidence references, a confidence level, and source citations

### Scoring & Conformance (SCOR)

- [ ] **SCOR-01**: Tool computes conformance/maturity scores per framework deterministically from adjudicated findings
- [ ] **SCOR-02**: Tool identifies gaps (controls with no or partial conformance)
- [ ] **SCOR-03**: Every score decomposes to its evidence + control + run manifest (full traceability)
- [ ] **SCOR-04**: NIST SP 800-53 control-baseline (Low / Moderate / High) conformance is reported, with the 800-82 OT overlay noted
- [ ] **SCOR-05**: NIST CSF 2.0 maturity/tier is reported per function

### Defensibility & Human-in-the-Loop (QUAL)

- [ ] **QUAL-01**: Assessor can accept / edit / reject each AI finding, and the adjudication state is part of the finding data model
- [ ] **QUAL-02**: Only adjudicated findings feed scoring and reports
- [ ] **QUAL-03**: Every assessment run records a manifest (model, quantization, corpus version) for reproducibility and provenance
- [ ] **QUAL-04**: A gold-set evaluation harness measures hallucinated-citation and false-conformance rates and acts as a release gate

### Reporting & Remediation (RPT)

- [ ] **RPT-01**: Tool generates an executive summary
- [ ] **RPT-02**: Tool generates detailed findings with evidence citations and risk ratings
- [ ] **RPT-03**: Tool generates a prioritized remediation roadmap (ranked by effort/impact, phased)
- [ ] **RPT-04**: Reports export to a shareable format (e.g., PDF / DOCX / Markdown)

### Application & Privacy (APP)

- [ ] **APP-01**: Local web UI lets the assessor create engagements, upload evidence, run assessments, review/adjudicate findings, and view/export reports
- [ ] **APP-02**: Long-running assessments run as async jobs with progress feedback
- [ ] **APP-03**: All AI inference runs on local models; no client data leaves the machine

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Extended Ingestion

- **EVIDX-01**: Fully automated network-diagram topology extraction without human confirmation
- **EVIDX-02**: Automated network-segmentation/zone derivation (per NIST SP 800-82) from topology + config

### Extended Standards

- **STDX-01**: IEC 62443 mapping as an optional bring-your-own-licensed-copy overlay (deferred; v1 is NIST public-domain only)
- **STDX-02**: Sector regulatory overlays (NERC CIP, TSA pipeline directives, EPA)

### Collaboration

- **COLLAB-01**: Multi-user / multi-assessor collaboration on an engagement

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Cloud / API LLM calls on client data | Privacy is the core value — OT client data must never leave the machine |
| Live / agentic connection to OT networks; active scanning | Ohm AI analyzes provided evidence; it must not touch production OT systems (safety) |
| Multi-tenant / client-facing SaaS | v1 is a single-user assessor tool |
| Redistributing third-party copyrighted standards text (e.g. IEC 62443) | v1 is NIST public-domain only; copyrighted standards (and AI ingestion of them) are out of scope — see ADR-001 |
| IEC 62443 mapping | Dropped from v1 in the NIST re-base (ADR-001); reconsidered later only as an optional BYO-licensed-copy overlay (STDX-01) |

## Traceability

Which phases cover which requirements. Populated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| STD-01 | Phase 1 | Pending |
| STD-02 | Phase 1 | Pending |
| STD-03 | Phase 1 | Pending |
| STD-04 | Phase 1 | Pending |
| EVID-01 | Phase 2 | Complete |
| EVID-02 | Phase 2 | Complete |
| EVID-03 | Phase 2 | Complete |
| EVID-04 | Phase 2 | Complete |
| EVID-05 | Phase 2 | Complete |
| EVID-06 | Phase 2 | Complete |
| EVID-07 | Phase 2 | Complete |
| EVID-08 | Phase 2 | Complete |
| EVID-09 | Phase 2 | Complete |
| EVID-10 | Phase 2 | Complete |
| SCOR-03 | Phase 3 | Pending |
| QUAL-03 | Phase 3 | Pending |
| RAG-01 | Phase 4 | Pending |
| RAG-02 | Phase 4 | Pending |
| RAG-03 | Phase 4 | Pending |
| RAG-04 | Phase 4 | Pending |
| ASMT-04 | Phase 4 | Pending |
| ASMT-06 | Phase 4 | Pending |
| QUAL-04 | Phase 4 | Pending |
| ASMT-01 | Phase 5 | Pending |
| ASMT-02 | Phase 5 | Pending |
| ASMT-03 | Phase 5 | Pending |
| ASMT-05 | Phase 5 | Pending |
| SCOR-01 | Phase 6 | Pending |
| SCOR-02 | Phase 6 | Pending |
| SCOR-04 | Phase 6 | Pending |
| SCOR-05 | Phase 6 | Pending |
| QUAL-01 | Phase 7 | Pending |
| QUAL-02 | Phase 7 | Pending |
| RPT-01 | Phase 7 | Pending |
| RPT-02 | Phase 7 | Pending |
| RPT-03 | Phase 7 | Pending |
| RPT-04 | Phase 7 | Pending |
| APP-02 | Phase 8 | Pending |
| APP-01 | Phase 9 | Pending |
| APP-03 | Phase 9 | Pending |

**Coverage:**
- v1 requirements: 36 total
- Mapped to phases: 36 ✓
- Unmapped: 0

---
*Requirements defined: 2026-06-05*
*Last updated: 2026-06-25 — re-based standards layer IEC 62443 → NIST-only (ADR-001)*
