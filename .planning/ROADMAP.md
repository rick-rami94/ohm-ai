# Roadmap: Ohm AI

## Overview

Ohm AI turns a pile of raw OT site evidence into a defensible, standards-mapped assessment without any client data leaving the assessor's machine. The build order is dictated by hard component dependencies and the project's existential risk (a confident-but-wrong signed assessment). Two non-retrofittable foundations come first: the standards-as-data + NIST CSF 2.0 ↔ SP 800-53 crosswalk catalog (sourced from official public-domain NIST OLIR mappings), and the traceability data model. The standards basis is **NIST-only** (CSF 2.0 + SP 800-53 Rev 5 with the SP 800-82 Rev 3 OT overlay, informed by SP 800-30) — all US public-domain, so no copyrighted-standards text is redistributed (see ADR-001). Deterministic plumbing (evidence pipeline, scoring arithmetic, crosswalk resolution, report structure) is built and tested separately from the non-deterministic LLM reasoning layer. The grounding + citation-verification + eval-harness contract is proven in a single network-segmentation & architecture vertical slice (NIST SP 800-82 Rev 3 + CSF 2.0 + 800-53) before scaling to the remaining domains. Async orchestration wraps the working pipeline, and the local web UI is built last on a stable backend contract.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Standards-as-Data + Crosswalk Foundation** - Versioned NIST CSF 2.0 + SP 800-53 (with 800-82 OT overlay) control catalog and deterministic CSF↔800-53 crosswalk from official NIST OLIR mappings
- [x] **Phase 2: Evidence Pipeline** - Deterministic ingest/parse/normalize of heterogeneous OT evidence into a common internal model (completed 2026-06-06)
- [ ] **Phase 3: Traceability Data Model + Persistence** - SQLite schema linking finding -> evidence -> control -> score -> run manifest, with engagement isolation
- [ ] **Phase 4: Network Segmentation & Architecture Vertical Slice (RAG + Grounded Agent + Eval Gate)** - One domain end-to-end proving retrieve -> grounded finding -> verified citation -> mini-report, with the eval harness as a release gate
- [ ] **Phase 5: Remaining Domain Agents** - Replicate the proven pattern across all assessment domains and the full NIST control set (CSF 2.0 functions + 800-53 families with 800-82 OT overlay)
- [ ] **Phase 6: Scoring Engine + Cross-Framework Projection** - Deterministic conformance/maturity scores, gap identification, and dual-framework (CSF + 800-53) finding projection
- [ ] **Phase 7: Report-Writer + Remediation Roadmap + Adjudication** - Human-in-the-loop adjudication gating narrative report, prioritized roadmap, and shareable export
- [ ] **Phase 8: Async Job Orchestration + Progress** - Long-running assessments run as resumable async jobs with progress feedback
- [ ] **Phase 9: Local Web UI** - HTMX/Jinja UI for the full create -> upload -> run -> review -> export workflow, all-local

## Phase Details

### Phase 1: Standards-as-Data + Crosswalk Foundation
**Goal**: A versioned, queryable NIST control catalog (CSF 2.0 + SP 800-53 Rev 5 with the SP 800-82 Rev 3 OT overlay) plus a deterministic CSF 2.0 ↔ 800-53 crosswalk — sourced from official public-domain NIST OLIR mappings — that agents map findings against.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: STD-01, STD-02, STD-03, STD-04
**Success Criteria** (what must be TRUE):
  1. A code query returns structured requirement records for NIST CSF 2.0 and SP 800-53 Rev 5 (stable IDs, authored rubric text, control family + baseline + OT-overlay flag, public NIST source citation, version/edition metadata)
  2. All shipped standards content is NIST public-domain (no third-party copyrighted standards text); each control carries an authored rubric paraphrase + a public NIST source reference
  3. A deterministic crosswalk call (not an LLM) projects a CSF subcategory onto its 800-53 controls (and vice versa) with per-row provenance and NIST OLIR relationship type
  4. Every emitted CSF subcategory ID validates against the official CSF 2.0 control list (GOVERN exists; no 1.1 phantom IDs)
**Plans**: plans
- [x] 01-01-PLAN.md — Walking Skeleton: scaffold + models + deterministic seed->SQLite build + catalog query + bidirectional crosswalk resolver + CSF allow-list gate, proven end-to-end on a tiny fixture set (Wave 1) *(62443 scaffolding superseded by ADR-001)*
- [x] 01-02-PLAN.md — Full CSF 2.0 catalog (106 subcategories) + de-withdrawn 106-id allow-list builder/snapshot + hardened allow-list gate (Wave 2)
- [x] 01-03-PLAN.md — ~~62443 ID-skeleton scaffolder + authored rubric for -3-3/-3-2/-2-1~~ *(superseded/retired by ADR-001 NIST re-base)* (Wave 2)
- [ ] 01-05-PLAN.md — NIST re-base / migration: drop 62443 seeds + scaffolder, generalize models (baseline/family/OT-overlay + OLIR-typed crosswalk), add curated SP 800-53 Rev 5 OT-relevant seed, retarget importer (Wave 3)
- [ ] 01-04-PLAN.md — Full crosswalk on the NIST schema: CSF 2.0 ↔ 800-53 from official OLIR / CSF-2.0 informative-reference mappings + CSF 1.1→2.0 bridge for legacy refs (Wave 3, after 01-05)

### Phase 2: Evidence Pipeline
**Goal**: Heterogeneous OT site evidence is ingested, parsed, and normalized into a common internal model that downstream agents read, with assessor confirmation gates where extraction is unreliable.
**Mode:** mvp
**Depends on**: Phase 1 (catalog informs metadata vocabulary; can largely proceed in parallel)
**Requirements**: EVID-01, EVID-02, EVID-03, EVID-04, EVID-05, EVID-06, EVID-07, EVID-08, EVID-09, EVID-10
**Success Criteria** (what must be TRUE):
  1. Assessor can create an engagement that isolates one client's evidence from all others, and load asset inventories, interview notes, policies, prior assessments, and vuln scan exports into a normalized internal model
  2. Firewall/ACL configs parse into a vendor-aware intermediate representation that preserves rule order and implicit-deny, and unknown dialects fail loudly rather than partial-parse
  3. Network-diagram topology is extracted as a draft the assessor must confirm/correct before any zones/conduits analysis runs on it
  4. Assessor can review and correct normalized data (e.g., asset column mapping) before an assessment runs, and no agent ever reads a raw file
**Plans**: 6 plans
- [x] 02-01-PLAN.md — Scaffold + keystone EvidenceItem model + engagement isolation + sha256 blobs + per-engagement SQLite + parser registry + ingest + EVID-10 review contract (EVID-01/09/10) [Wave 0]
- [x] 02-02-PLAN.md — Asset inventory slice: pandas/openpyxl + column-mapping proposal/correction (EVID-02/10) [Wave 1]
- [x] 02-03-PLAN.md — Firewall/ACL IR slice: vendor-detect -> IOS/ASA/Junos adapters -> ordered FirewallRuleIR + implicit-deny; FortiGate/unknown fail loud (EVID-04) [Wave 1]
- [x] 02-04-PLAN.md — Vuln-scan slice: defusedxml Nessus (proven) + pluggable adapter stubs for Tenable.ot/Claroty/Dragos; XXE-safe; unknown schema fails loud (EVID-05) [Wave 1]
- [x] 02-05-PLAN.md — Document slice: PyMuPDF fast path + Docling fallback -> DocumentEvidence text+spans (interview notes/policy/prior assessment) (EVID-03/06/07) [Wave 1]
- [x] 02-06-PLAN.md — Network-diagram slice: RapidOCR labels-only -> TopologyDraft(draft) + assessor confirmation gate blocking analysis until confirmed (EVID-08) [Wave 1]

### Phase 3: Traceability Data Model + Persistence
**Goal**: The shared persistence contract every later component reads/writes: a SQLite schema linking finding -> evidence span -> control ID+version -> score -> run manifest, with per-engagement isolation, designed before any findings exist.
**Mode:** mvp
**Depends on**: Phase 1, Phase 2
**Requirements**: SCOR-03, QUAL-03
**Success Criteria** (what must be TRUE):
  1. A finding record stores its evidence span, cited clause ID+version, model/quantization/corpus version/prompt-template hash, and timestamp
  2. Every score can decompose (drill down) to its underlying per-control findings and their cited evidence
  3. Each assessment run persists a reproducibility manifest (model, quantization, corpus version) attached to its outputs
  4. Vector and relational data are namespaced per engagement so one client's evidence can never leak into another's assessment
**Plans**: TBD

### Phase 4: Network Segmentation & Architecture Vertical Slice (RAG + Grounded Agent + Eval Gate)
**Goal**: Prove the full retrieve -> judge -> structured-finding -> verified-citation -> score -> mini-report loop on local models for one domain (network segmentation & architecture, NIST SP 800-82 Rev 3 + CSF 2.0 + 800-53), and stand up the eval harness as a release gate before any other domain runs. The LLM sits behind an injectable client so the deterministic seams run key-free/offline in CI; the live eval runs on the local Ollama box.
**Mode:** mvp
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: RAG-01, RAG-02, RAG-03, RAG-04, ASMT-04, ASMT-06
**Success Criteria** (what must be TRUE):
  1. The standards corpus is indexed into a local vector store with clause-aware chunking, and the segmentation/architecture agent produces findings grounded only in retrieved standards text (no open-book invention)
  2. Every finding's citation is mechanically verified (cited clause exists and quoted text matches a retrieved chunk) and each finding carries evidence references, confidence, and source citations
  3. The agent emits an explicit "insufficient evidence" verdict instead of fabricating a conformance judgment when retrieval does not support a determination
  4. Segmentation/architecture analysis emits structured findings mapped to NIST SP 800-82 Rev 3 guidance + CSF PR.IR / PR.AA / ID.AM-03 and the 800-53 SC-7 family (network segmentation, boundary protection, data flows), and a minimal one-domain report
  5. A gold-set eval harness measures hallucinated-citation and false-conformance rates and gates release (QUAL-04)
**Plans**: TBD
**UI hint**: yes

### Phase 5: Remaining Domain Agents
**Goal**: Replicate the proven Phase 4 pattern across every assessment domain and the full NIST control set, so the multi-agent assessment covers the SP 800-53 control families (with the 800-82 OT overlay) and all six CSF 2.0 functions including Govern.
**Mode:** mvp
**Depends on**: Phase 4
**Requirements**: ASMT-01, ASMT-02, ASMT-03, ASMT-05
**Success Criteria** (what must be TRUE):
  1. Multiple domain agents (network/segmentation, access control, asset management, incident response, security program/governance) run under a deterministic orchestrator with typed handoffs and no cross-agent contradictions on shared evidence
  2. Domain agents produce structured findings mapped to NIST SP 800-53 Rev 5 controls with the SP 800-82 Rev 3 OT overlay applied
  3. Domain agents produce structured findings mapped to NIST CSF 2.0 subcategories across all six functions including Govern
  4. The program/governance agent produces findings mapped to CSF 2.0 GOVERN and the 800-53 PM (program management) family
**Plans**: TBD

### Phase 6: Scoring Engine + Cross-Framework Projection
**Goal**: Deterministic aggregation of adjudication-ready findings into per-framework conformance/maturity scores with gap identification, projecting every finding onto both CSF 2.0 and 800-53 via the crosswalk.
**Mode:** mvp
**Depends on**: Phase 5, Phase 3 (uses crosswalk from Phase 1)
**Requirements**: SCOR-01, SCOR-02, SCOR-04, SCOR-05
**Success Criteria** (what must be TRUE):
  1. The tool computes conformance/maturity scores per framework deterministically (no LLM arithmetic) from findings, reproducibly across runs
  2. The tool identifies gaps (controls with no or partial conformance) to drive the remediation roadmap
  3. NIST SP 800-53 control-baseline (Low/Moderate/High) conformance is reported, with the 800-82 OT overlay noted
  4. NIST CSF 2.0 maturity/tier is reported per function, and every finding carries both its native and crosswalk-projected framework IDs (CSF + 800-53)
**Plans**: TBD

### Phase 7: Report-Writer + Remediation Roadmap + Adjudication
**Goal**: The full consulting deliverable chain, gated by human-in-the-loop adjudication: assessor accepts/edits/rejects each finding, only adjudicated findings feed reports, and the tool produces a narrative report plus a prioritized remediation roadmap exportable in a shareable format.
**Mode:** mvp
**Depends on**: Phase 6
**Requirements**: QUAL-01, QUAL-02, RPT-01, RPT-02, RPT-03, RPT-04
**Success Criteria** (what must be TRUE):
  1. Assessor can accept/edit/reject each AI finding, the adjudication state is part of the finding data model, and only adjudicated findings feed scoring and reports
  2. The tool generates an executive summary and detailed findings with evidence citations and OT-aware risk ratings, every assertion traceable back to finding -> evidence -> clause
  3. The tool generates a prioritized remediation roadmap (ranked by effort/impact, phased) tied to gap findings
  4. Reports export to a shareable format (PDF / DOCX / Markdown)
**Plans**: TBD
**UI hint**: yes

### Phase 8: Async Job Orchestration + Progress
**Goal**: Wrap the working end-to-end pipeline in production-grade async infrastructure so long-running assessments run as resumable jobs with progress feedback and hard caps.
**Mode:** mvp
**Depends on**: Phase 7
**Requirements**: APP-02
**Success Criteria** (what must be TRUE):
  1. Starting an assessment returns a job id immediately and the run proceeds in the background without blocking
  2. Per-domain progress is streamed to the client during a run
  3. A crashed or cancelled run can resume from a checkpoint rather than restart, and runs terminate on hard iteration/wall-clock caps with an explicit incomplete status
**Plans**: TBD
**UI hint**: yes

### Phase 9: Local Web UI
**Goal**: A local web UI over the stable backend contract lets the assessor run the entire workflow (create engagement, upload evidence, run assessment, review/adjudicate findings, view scores, export reports), with all inference local and no client data leaving the machine.
**Mode:** mvp
**Depends on**: Phase 8
**Requirements**: APP-01, APP-03
**Success Criteria** (what must be TRUE):
  1. Assessor can, from the web UI, create engagements, upload evidence, run an assessment, review/adjudicate findings, and view/export reports
  2. Scores and findings surface grounding/confidence and drill down to evidence + citation; abstention is shown as a visible normal outcome; no one-shot generate-and-export without review
  3. All AI inference runs on local models and no client data leaves the machine (verifiable: default-deny egress, no external API calls)
**Plans**: TBD
**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Standards-as-Data + Crosswalk Foundation | 2/4 | In Progress (NIST re-base) |  |
| 2. Evidence Pipeline | 6/6 | Complete   | 2026-06-06 |
| 3. Traceability Data Model + Persistence | 0/TBD | Not started | - |
| 4. Network Segmentation & Architecture Vertical Slice | 0/TBD | Not started | - |
| 5. Remaining Domain Agents | 0/TBD | Not started | - |
| 6. Scoring Engine + Cross-Framework Projection | 0/TBD | Not started | - |
| 7. Report-Writer + Remediation Roadmap + Adjudication | 0/TBD | Not started | - |
| 8. Async Job Orchestration + Progress | 0/TBD | Not started | - |
| 9. Local Web UI | 0/TBD | Not started | - |
