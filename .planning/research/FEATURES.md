# Feature Research

**Domain:** Local-first, multi-agent OT/ICS cybersecurity assessment & GRC-conformance tooling (analysis + reporting; no live scanning)
**Researched:** 2026-06-05
**Confidence:** HIGH (standards structure verified against IEC/NIST primary sources; commercial tool landscape verified via vendor docs + Gartner CPS MQ 2025; consulting deliverable patterns verified via multiple practitioner sources)

---

## Domain Framing

Ohm AI sits at an unusual intersection: it is **not** an OT visibility/monitoring platform (Dragos, Claroty, Nozomi, Armis, Tenable.ot) and it is **not** a generic GRC SaaS (Centraleyes, Isora). Those competitors either (a) passively sniff live OT traffic to build asset inventories and detect threats, or (b) provide cloud-hosted control-mapping questionnaires. Ohm AI is the **assessor's analytical engine** — it ingests evidence a consultant already collected during an engagement and produces the standards-mapped deliverable chain (scores -> report -> roadmap) that those platforms produce *as a professional-services add-on*, not as software.

This means the feature set is borrowed from **two** lineages:
1. The *services* arm of OT vendors (Dragos OT Cybersecurity Assessment, Claroty/Kudelski/Thales OT assessment services) — these define the *deliverable* expectations.
2. The *control-mapping/conformance* arm of GRC tools — these define the *scoring and traceability* expectations.

The core differentiator over a manual spreadsheet assessment is: **AI does the first-pass evidence-to-control mapping and finding drafting, locally, with full citation traceability and human-in-the-loop correction.** Everything below is evaluated against that thesis.

---

## Feature Landscape

### Table Stakes (Users Expect These)

Without these the assessment is incomplete or **indefensible** (cannot survive client/auditor scrutiny).

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Multi-format evidence ingestion (7 input types)** | The entire premise. Evidence arrives as PDFs, XLSX/CSV, config text dumps, scanner exports. | HIGH | PDF (diagrams + policy docs), XLSX/CSV (asset inventory, vuln exports), plaintext (firewall/ACL configs), DOCX (interview notes, prior assessments). Each needs a dedicated parser. Diagrams are the hardest (vision/OCR). |
| **Evidence normalization to a common internal model** | Agents must reason over a uniform representation, not raw files. | HIGH | Normalize to: assets (with Purdue level, zone, protocols, criticality), network edges/flows, controls-observed, policy statements, findings-from-prior. This is the schema everything downstream depends on. |
| **Asset inventory consolidation & deduplication** | Same asset appears in diagram + inventory spreadsheet + scan export under different names/IPs. | HIGH | Entity resolution across sources. Maps to CSF **ID.AM** and 62443-3-2 ZCR 1 (SuC identification). Foundation for zone modeling. |
| **Purdue-model / zone-and-conduit reconstruction** | 62443-3-2 ZCR 3 requires partitioning SuC into zones/conduits. Assessors expect the tool to *propose* this from the diagram + inventory. | HIGH | L0-L5 leveling; identify conduits (cross-zone communication channels). Differentiator-adjacent but expected in any 62443 assessment. |
| **Control-by-control assessment against each framework** | Conformance assessment IS control-by-control evaluation. | HIGH | 62443-3-3: 51 SRs across 7 FRs. CSF 2.0: 106 subcategories across 6 functions. 62443-2-1: program elements. 62443-3-2: 7 ZCR steps. The agents' core job. |
| **Evidence-to-control traceability (citations)** | A finding without a cited source is an opinion, not an assessment. Auditors demand it. | HIGH | Every control verdict must link back to the exact evidence chunk (file + page/cell/line). This is the single most important defensibility feature. Requires RAG with source spans. |
| **Conformance / maturity scoring per framework** | Clients expect a score (SL achieved vs SL-T, CSF tier, 62443-2-1 ML). | MEDIUM | 62443-3-3: capability SL 1-4 per zone. CSF 2.0: Tier 1-4 (Partial/Risk-Informed/Repeatable/Adaptive). 62443-2-1: ML 1-3 program maturity. Aggregation rules matter. |
| **Gap identification (current vs target)** | Gap = (target SL/tier) - (assessed SL/tier). The whole point of a conformance assessment. | MEDIUM | Per-control gap list, rolled up per domain/zone. Drives the roadmap. |
| **Narrative assessment report generation** | The deliverable. Exec summary + detailed findings + risk ratings + methodology. | MEDIUM | Must read like a consultant wrote it. Local-model quality risk is highest here — needs structured templating, not free-form generation. |
| **Executive summary** | Non-technical stakeholders (plant manager, board) read only this. | MEDIUM | Risk posture, top findings, headline scores, business-language framing. |
| **Detailed findings with risk ratings** | Body of the report. Each finding: description, affected assets, evidence, severity, recommendation. | MEDIUM | Risk rating should be consequence-driven (OT) not CVSS-driven. Likelihood x impact. |
| **Prioritized remediation roadmap (effort/impact)** | Clients pay for *what to do next*, sequenced. | MEDIUM | Findings -> remediation items, ranked by impact/effort, grouped into phases with rough timelines. Maps gaps to fixes. |
| **Project / engagement management** | One assessor, multiple client engagements, must not cross-contaminate data. | MEDIUM | Each engagement = isolated workspace (evidence, scope, frameworks-in-scope, outputs). Critical given client-data sensitivity. |
| **Human review & edit of every AI finding** | AI findings are *drafts*. The assessor signs the report and is liable. | HIGH | The assessor must accept/edit/reject every finding and verdict before it enters the report. Non-negotiable for defensibility and for trusting a local (weaker) model. |
| **Local-only execution (no client data egress)** | The core value proposition; a hard constraint, not a feature. | HIGH | All inference local (Ollama/llama.cpp). RAG index local. No telemetry. This is table stakes *for this product specifically*. |
| **Document export (PDF/DOCX)** | Deliverable must leave the tool in a client-presentable format. | MEDIUM | DOCX preferred (consultants edit it further). PDF for final. Branded template. |

### Differentiators (Competitive Advantage)

What makes Ohm AI better than a senior consultant with a spreadsheet and Word.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Multi-agent analysis split by assessment domain** | Mirrors how assessors actually reason; lets each agent specialize (network arch vs access control vs IR vs governance) and map cleanly onto both 62443 and CSF. | HIGH | The architectural bet. Domain agents -> framework-mapping. Reduces prompt overload and improves local-model accuracy via narrow scope. |
| **RAG over standards text for citation-grounded mapping** | Local models are weak at dense standards recall; retrieval compensates and produces *verifiable* control citations. | HIGH | Index 62443-3-2/-3-3/-2-1 + CSF 2.0 core. Every verdict cites the standard clause AND the client evidence. Directly mitigates the stated quality risk. |
| **Cross-framework control crosswalk** | One evidence item satisfies a 62443-3-3 SR, a CSF subcategory, AND a 62443-2-1 element simultaneously — assess once, map everywhere. | MEDIUM | Pre-built crosswalk (CSF 2.0 <-> 62443 mappings exist from ISA/NIST). Huge time-saver; reduces redundant assessor effort. The "spreadsheet" can't do this. |
| **Automatic zone/conduit proposal from diagram + inventory** | Drafting the 62443-3-2 zone model by hand is hours of work; AI proposes, assessor confirms. | HIGH | Depends on diagram parsing + asset consolidation. The biggest manual-labor reduction in a 62443 engagement. |
| **Consequence-driven (OT-aware) risk ranking** | OT risk is about safety/availability/physical consequence, not just CVSS. Protocol- and Purdue-aware ranking. | MEDIUM | Weight findings by asset criticality, Purdue level, and process consequence — not just vuln severity. Distinguishes from IT-GRC tools. |
| **Evidence-gap detection ("you didn't give me X")** | Tells the assessor what's *missing* to support a verdict — turns "insufficient evidence" into an actionable collection list. | MEDIUM | For controls with no supporting evidence, flag as "unassessed — needs evidence" rather than silently failing or hallucinating a pass. |
| **Prior-assessment delta / re-assessment mode** | Ingest last year's assessment; show what improved, regressed, or stayed open. | MEDIUM | Recurring-engagement value. Differentiator for retainer clients. Depends on prior-assessment ingestion + stable control IDs. |
| **Finding -> remediation -> control closure traceability** | Closes the loop: every roadmap item ties to the gap it closes and the control it satisfies. | MEDIUM | Makes the roadmap defensible and re-assessable. |
| **Confidence flagging on AI verdicts** | Surfaces *which* findings the model was unsure about, so the assessor reviews those first. | MEDIUM | Triages human-review effort. Especially valuable given local-model limitations. |
| **Firewall/ACL rule analysis for zone-boundary conformance** | Parse firewall/ACL configs to validate that conduits actually enforce zone separation (62443 restricted data flow, FR5). | HIGH | Maps observed rules to intended zone boundaries; flags overly-permissive cross-zone flows. Strong technical differentiator. |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **Live OT network scanning / active discovery** | "Wouldn't it be great if it just plugged in and found everything?" | Out of scope per PROJECT.md. Active scanning of OT can crash fragile PLCs/safety systems — a *safety* hazard. Also turns a desktop tool into an appliance. | Ingest exports from tools that already do this safely (Dragos/Nozomi/Tenable.ot exports, scan CSVs). |
| **Cloud / API LLM calls for analysis** | Frontier models reason better on dense standards. | Violates the core value: client OT data must never leave the machine. Topology + vuln data exposure is a confidentiality AND safety risk. | Local models + RAG + structured prompting + human review to close the quality gap. |
| **Multi-tenant / client-facing SaaS portal** | "Let clients log in and see their results." | v1 is the assessor's engine, not a client product. Multi-tenancy adds auth, isolation, hosting, and a huge attack surface for the most sensitive data imaginable. | Single-user local app; deliver outputs as exported documents. |
| **Fully autonomous "push-button" assessment (no human review)** | Speed; "let the AI just do it." | A signed assessment is a liability instrument. Local-model hallucination on standards is real. An unreviewed AI verdict is indefensible to a client or auditor. | Human-in-the-loop is mandatory; AI drafts, assessor adjudicates. |
| **Sector regulatory frameworks (NERC CIP, TSA, EPA)** | Some clients are utilities/pipelines. | Each is a deep, fast-changing compliance regime; deferred per PROJECT.md. Diverts focus from the 62443+CSF core. | Ship 62443 + CSF 2.0 well first; the crosswalk architecture makes adding frameworks later cleaner. |
| **62443-4-2 component-level requirements** | Completeness of the 62443 family. | Component-level (CR) assessment needs per-device deep data rarely available in an evidence package; deferred per PROJECT.md. | Stay at system (3-3), risk (3-2), and program (2-1) levels for v1. |
| **CVSS-only / IT-style vuln prioritization** | Familiar; scanners output CVSS. | In OT, a high-CVSS bug on an isolated, non-critical asset matters less than a medium one on a safety-adjacent PLC. CVSS-only misranks OT risk. | Consequence-driven ranking weighted by criticality + Purdue level + exposure. |
| **Real-time dashboards / continuous monitoring** | OT visibility platforms have them. | Ohm AI is a point-in-time *assessment* tool, not a monitoring product. Continuous monitoring requires live data Ohm AI deliberately doesn't touch. | Point-in-time assessment + re-assessment delta mode for periodic engagements. |
| **Auto-fixing / config remediation execution** | "Just fix the firewall for me." | The tool never touches client systems; executing changes on OT is dangerous and out of scope. | Generate *recommended* remediation; the client implements under change control. |

---

## Standards Mapping Reference

How the assessment domains map onto the in-scope frameworks (drives the multi-agent split and the scoring engine).

| Assessment Domain (agent) | IEC 62443-3-2 | IEC 62443-3-3 (FRs) | IEC 62443-2-1 | NIST CSF 2.0 |
|---------------------------|---------------|---------------------|---------------|--------------|
| **Network architecture / zones & conduits** | ZCR 1-5 (SuC, partition into zones/conduits, target SLs) | FR5 Restricted Data Flow; FR3 System Integrity | Network segmentation program elements | PR.IR (infrastructure resilience), PR.AA boundary, ID.AM-03 (data flows) |
| **Access control / identity** | (informs SL-T) | FR1 Identification & Authentication Control; FR2 Use Control | Account/access management policy | PR.AA (Identity, Auth, Access Control) |
| **Asset management** | ZCR 1 (SuC identification) | (capability context) | Asset inventory program | ID.AM (Asset Management) |
| **Vulnerability / patch management** | ZCR 5 (vuln & threat ID) | FR3 System Integrity | Patch mgmt program | ID.RA (Risk Assessment), PR.PS (Platform Security) |
| **Detection / monitoring** | — | FR6 Timely Response to Events | Monitoring program | DE (Detect — all categories) |
| **Incident response** | — | FR6 Timely Response to Events | IR program element | RS (Respond), RC (Recover) |
| **Data confidentiality / backup** | — | FR4 Data Confidentiality; FR7 Resource Availability | Backup/continuity program | PR.DS (Data Security), RC.RP (Recovery) |
| **Security program / governance** | ZCR 6-7 (risk acceptance, approval) | — | Core of 2-1: policy, org, roles, risk mgmt, maturity (ML 1-3) | GV (Govern — all 6 categories incl. supply chain) |

**Key structural facts (verified):**
- 62443-3-3: **7 Foundational Requirements**, ~51 System Requirements, capability **SL 1-4** (casual -> nation-state).
- 62443-3-2: **7 ZCR steps** (SuC ID -> initial risk -> partition zones/conduits -> further risk decision -> detailed risk assessment -> document SL-T/cyber requirements -> asset owner approval). Produces **SL-T** per zone/conduit.
- 62443-2-1: asset-owner security **program** requirements; maturity **ML 1-3** (informal -> documented -> organization-wide/managed).
- NIST CSF 2.0: **6 Functions** (Govern, Identify, Protect, Detect, Respond, Recover), **22 categories**, **106 subcategories**, **4 Tiers** (Partial/Risk-Informed/Repeatable/Adaptive).

---

## Feature Dependencies

```
Multi-format evidence ingestion (7 types)
    └──requires──> Evidence normalization (common internal model)
                       └──requires──> Asset inventory consolidation/dedup
                                          └──requires──> Zone/conduit reconstruction (ZCR)
                                                             └──requires──> Network arch agent assessment

Evidence normalization
    └──requires──> RAG index over standards text
                       └──enables──> Evidence-to-control traceability (citations)
                                         └──requires──> Control-by-control assessment
                                                            └──requires──> Conformance/maturity scoring
                                                                               └──requires──> Gap identification
                                                                                                  └──requires──> Remediation roadmap

Control-by-control assessment
    └──enhanced-by──> Cross-framework crosswalk (assess once, map everywhere)
    └──enhanced-by──> Confidence flagging
    └──enhanced-by──> Evidence-gap detection

Multi-agent split by domain ──organizes──> Control-by-control assessment

Human review & edit ──gates──> Narrative report generation
    (no finding enters the report until adjudicated)

Conformance scoring + Gap ID ──feed──> Narrative report + Exec summary + Roadmap

Project/engagement management ──isolates──> ALL of the above (per-engagement workspace)

Prior-assessment ingestion ──enables──> Re-assessment / delta mode
```

### Dependency Notes

- **Normalization is the keystone.** Every analysis feature reads the normalized model, not raw files. Build the schema first; it is the highest-leverage and highest-risk component.
- **Asset consolidation gates zone modeling gates network assessment.** You cannot partition into zones (ZCR 3) until you have a deduplicated asset+flow picture (ZCR 1). This forces ingestion -> normalization -> consolidation -> zoning ordering in the roadmap.
- **RAG index gates citation traceability gates defensibility.** Without grounded retrieval, control verdicts are unsourced and the differentiator collapses. RAG is an early phase, not a late polish.
- **The crosswalk multiplies the value of each assessment pass** but depends on control-by-control assessment existing first — it is an enhancer, not a prerequisite, so it can come in v1.x.
- **Human review gates the report.** Architecturally, the report generator must consume *adjudicated* findings only. Build the review/adjudication state into the finding data model from day one.
- **Engagement isolation wraps everything** and should exist before real client data is loaded — retrofitting isolation is risky with this data sensitivity.

---

## MVP Definition

### Launch With (v1) — proves the thesis end-to-end on a narrow slice

- [ ] **Engagement workspace** (isolated per client) — data isolation must exist before any real evidence loads.
- [ ] **Ingestion for the highest-value, lowest-effort formats first:** XLSX/CSV (asset inventory + vuln export), plaintext (firewall/ACL), DOCX/PDF text (policies, interview notes, prior assessment). *Diagram vision parsing can lag.*
- [ ] **Evidence normalization to common model** (assets, flows, controls-observed, policy statements).
- [ ] **Asset consolidation + manual-assisted zone/conduit assignment** (AI proposes Purdue level/zone; assessor confirms — full auto-zoning from diagrams deferred).
- [ ] **RAG index over 62443-3-3 + CSF 2.0** (start with the two most control-dense frameworks).
- [ ] **Multi-agent control-by-control assessment** for ~3 domains end-to-end (network arch, access control, governance) to prove the pattern.
- [ ] **Evidence-to-control citations** on every verdict.
- [ ] **Conformance scoring** (62443-3-3 SL per zone; CSF 2.0 tier) + **gap identification**.
- [ ] **Human review/adjudication UI** (accept/edit/reject per finding).
- [ ] **Report generation** (exec summary + detailed findings + risk ratings) and **remediation roadmap** (effort/impact).
- [ ] **DOCX/PDF export.**
- [ ] **Fully local execution.**

**MVP thesis test:** Can the assessor load a real evidence package, get AI-drafted, citation-grounded findings across 3 domains for 2 frameworks, correct them, and export a defensible report+roadmap — entirely offline?

### Add After Validation (v1.x)

- [ ] **Remaining assessment domains** (asset mgmt, vuln/patch, detection, IR, data confidentiality/backup) — trigger: core 3-domain pattern proven.
- [ ] **62443-3-2 full ZCR workflow + automatic zone/conduit proposal from diagrams** — trigger: diagram parsing reliable.
- [ ] **62443-2-1 program-maturity (ML) scoring** — trigger: governance agent solid.
- [ ] **Cross-framework crosswalk (assess once, map everywhere)** — trigger: multiple frameworks assessed independently and working.
- [ ] **Network diagram vision/OCR ingestion** — trigger: text-based ingestion stable.
- [ ] **Firewall/ACL deep rule analysis for conduit conformance** — trigger: zone model reliable.
- [ ] **Confidence flagging + evidence-gap detection** — trigger: enough real runs to calibrate.

### Future Consideration (v2+)

- [ ] **Prior-assessment delta / re-assessment mode** — defer until there's a corpus of prior Ohm AI outputs with stable control IDs.
- [ ] **Additional frameworks (NERC CIP, TSA, 62443-4-2)** — defer per PROJECT.md; crosswalk architecture eases later addition.
- [ ] **Consequence/quantitative risk modeling** (e.g., probabilistic loss estimates) — defer; needs validation that clients want it over qualitative ratings.
- [ ] **Custom report templating / branding system** — defer; one good template suffices for v1.

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Evidence ingestion (text-based formats) | HIGH | HIGH | P1 |
| Evidence normalization to common model | HIGH | HIGH | P1 |
| Asset consolidation/dedup | HIGH | HIGH | P1 |
| RAG over standards (62443-3-3 + CSF 2.0) | HIGH | HIGH | P1 |
| Multi-agent control-by-control assessment | HIGH | HIGH | P1 |
| Evidence-to-control citations | HIGH | MEDIUM | P1 |
| Human review/adjudication UI | HIGH | HIGH | P1 |
| Conformance scoring + gap ID | HIGH | MEDIUM | P1 |
| Report + exec summary generation | HIGH | MEDIUM | P1 |
| Remediation roadmap (effort/impact) | HIGH | MEDIUM | P1 |
| Engagement workspace isolation | HIGH | MEDIUM | P1 |
| DOCX/PDF export | HIGH | MEDIUM | P1 |
| Zone/conduit auto-proposal (full 3-2 ZCR) | HIGH | HIGH | P2 |
| Cross-framework crosswalk | HIGH | MEDIUM | P2 |
| Network diagram vision ingestion | MEDIUM | HIGH | P2 |
| Firewall/ACL conduit-conformance analysis | HIGH | HIGH | P2 |
| 62443-2-1 maturity (ML) scoring | MEDIUM | MEDIUM | P2 |
| Confidence flagging | MEDIUM | MEDIUM | P2 |
| Evidence-gap detection | HIGH | MEDIUM | P2 |
| Consequence-driven risk ranking | HIGH | MEDIUM | P2 |
| Prior-assessment delta mode | MEDIUM | MEDIUM | P3 |
| Additional frameworks (NERC/TSA/4-2) | MEDIUM | HIGH | P3 |
| Quantitative risk modeling | LOW | HIGH | P3 |

**Priority key:** P1 = must have for launch · P2 = should have, add when possible · P3 = future consideration

---

## Competitor Feature Analysis

| Feature | OT Vendors (Dragos/Claroty/Tenable.ot) | GRC Tools (Centraleyes/Isora) | Ohm AI Approach |
|---------|----------------------------------------|-------------------------------|-----------------|
| Asset inventory | Live passive discovery from network traffic | Manual entry / connectors | Consolidate from *provided* evidence (inventory + diagram + scan exports); no live touch |
| Zone/conduit modeling | Network Perception (Dragos) maps from configs/topology | N/A | AI proposes from diagram+inventory; assessor confirms (62443-3-2 ZCR) |
| 62443/CSF conformance | Professional-services deliverable (human consultants) | Questionnaire + control scoring (cloud) | AI-drafted, citation-grounded, local, human-adjudicated |
| Evidence-to-control traceability | In consultant's manual report | Attach evidence to control rows | RAG with source spans; auto-cited per verdict |
| Reporting | Consultant-authored Word/PDF | Auto-generated dashboards/exports | AI-drafted narrative + exec summary + roadmap, assessor-edited, DOCX/PDF |
| Risk ranking | Consequence/threat-intel driven | CVSS / generic likelihood-impact | Consequence-driven, Purdue/criticality-weighted |
| Deployment | Appliance + cloud | Cloud SaaS | Strictly local desktop/web app — no egress |
| Cross-framework mapping | Manual | Some crosswalks (cloud) | Built-in crosswalk: assess once, map to 62443 + CSF |

**Positioning takeaway:** Ohm AI productizes the *services deliverable* that OT vendors charge consultants to produce by hand, and does it with the *control-mapping rigor* of a GRC tool — but local-only and single-assessor. No competitor occupies this exact niche; the closest analog is a consultant's private spreadsheet+Word workflow, which Ohm AI directly replaces and accelerates.

---

## Sources

Standards (primary/authoritative):
- IEC 62443-3-2 (zones, conduits, ZCR 1-7, SL-T) — ANSI/ISA preview & IEC standard: https://www.isa.org/getmedia/4cfc5f8a-1f19-4e97-9382-c7d46e3b04a5/isa-62443-3-2-toc.pdf , https://webstore.ansi.org/preview-pages/IEC/preview_iec62443-3-2%7Bed1.0%7Den.pdf
- IEC 62443-3-3 (7 FRs, ~51 SRs, SL 1-4): https://www.iecee.org/certification/iec-standards/iec-62443-3-32013 , https://teeptrak.com/en/iec-62443-3-3-system-requirements-2026/
- IEC 62443-2-1 (program, ML levels): https://en.wikipedia.org/wiki/IEC_62443 , https://cybersecurityot.com/what-are-maturity-levels-as-per-iec-62443/
- ISA/IEC 62443 <-> CSF mapping (Security Maturity Model): https://www.isagca.org/hubfs/2023%20ISA%20Website%20Redesigns/ISAGCA/PDFs/SMM-62443-Asset-Owner-Product-Supplier-Service_20230809.pdf
- NIST CSF 2.0 (6 functions, 22 categories, 106 subcategories, 4 tiers): https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf

Commercial landscape & deliverable patterns:
- Dragos OT Cybersecurity Assessment (ZCR 2.1/3.1, DRAR 12 deliverables): https://www.dragos.com/services/ot-cybersecurity-assessment/ , https://www.dragos.com/resources/datasheet/ot-cybersecurity-assessments/
- Dragos + Network Perception (zone/conduit from configs): https://industrialcyber.co/news/dragos-picks-up-network-perception-to-enhance-ot-network-visibility-and-security/
- Gartner CPS Protection MQ 2025 leaders / vendor comparison: https://www.elisity.com/blog/leading-vendors-for-securing-ot-and-industrial-control-systems-in-2026 , https://iotsecurityinstitute.com/iotsec/iot-security-institute-cyber-security-articles/247-navigating-the-ot-security-landscape-a-comparison-of-claroty,-nozomi-networks,-and-dragos
- ISA/IEC 62443 scoring (GRC): https://www.centraleyes.com/isa-iec-62443/
- OT gap assessment / remediation roadmap deliverable structure: https://shieldworkz.com/blogs/conducting-an-ot-cybersecurity-gap-assessment-template-and-prioritized-remediation-plan , https://frenos.io/what-is-an-ot-assessment

Confidence note: Standards structure and deliverable expectations are HIGH confidence (multiple corroborating sources incl. primary standards). Exact internal-schema and local-model-quality tradeoffs are MEDIUM (implementation-dependent, to be validated during build).

---
*Feature research for: local-first multi-agent OT/ICS assessment & GRC-conformance tool*
*Researched: 2026-06-05*
