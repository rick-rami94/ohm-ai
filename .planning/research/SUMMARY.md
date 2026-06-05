# Project Research Summary

**Project:** Ohm AI
**Domain:** Local-first, multi-agent OT/ICS cybersecurity assessment and GRC-conformance tool
**Researched:** 2026-06-05
**Confidence:** MEDIUM-HIGH overall (stack HIGH, features HIGH, architecture MEDIUM-HIGH, pitfalls HIGH)

## Executive Summary

Ohm AI is an assessor's analytical engine that ingests heterogeneous OT site evidence (diagrams, asset inventories, configs, scan exports, policy documents) and produces defensible, standards-mapped deliverables: conformance scores, a narrative assessment report, and a prioritized remediation roadmap — all locally, with no client data egress. It occupies a gap between OT visibility platforms (Dragos, Claroty, Tenable.ot), which do live passive discovery, and cloud GRC tools (Centraleyes, Isora), which do questionnaire-based control mapping. The closest current analog is a senior consultant armed with a spreadsheet and Word, which Ohm AI directly replaces and accelerates. The defining constraint — client OT data must never leave the machine — forces a strictly local model architecture and shapes every technical decision downstream.

The recommended approach is a layered pipeline with a hard architectural principle at its center: split deterministic data plumbing (ingest, parse, chunk, embed, crosswalk lookup, scoring arithmetic, report assembly) from non-deterministic LLM reasoning (domain analysis, finding extraction, narrative prose). Local models at the 70B-class tier are the minimum for a defensible deliverable; anything smaller is marginal for dense, cross-referenced standards reasoning. RAG with reranking, citation verification, and human-in-the-loop adjudication are load-bearing architectural elements, not optional polish — they exist to close the quality gap between local models and frontier APIs. The recommended stack consensus is: Ollama runtime, Qwen3 32B or 70B-class primary model (hardware-dependent), Pydantic-AI for structured output, LanceDB embedded vector store, Docling for document parsing, SQLite for traceability, and FastAPI+HTMX for the UI. Orchestration favors Pydantic-AI for a simpler scripting pattern or LangGraph for durable checkpoints on long-running jobs — both are defensible with different tradeoffs.

The two existential risks are: (1) a confident, well-formatted, wrong assessment that the assessor signs — mitigated by mandatory citation verification, constrained structured output, an eval harness with a gold set, and human-in-the-loop gating before any finding enters a report; (2) a copyright violation from embedding IEC 62443 text — IEC/ISA 62443 is paywalled and copyrighted, and ISA has explicitly prohibited embedding its IP into AI tools without written permission. NIST CSF 2.0 is public domain and safe to embed freely. The 62443 path requires either a bring-your-own-licensed-copy ingest or an authored paraphrased rubric shipping zero verbatim standard text. This is a blocking architectural decision that must be resolved before the RAG ingestion path is built.

---

## Key Findings

### Recommended Stack

The stack converges clearly across research files. Ollama is the correct local LLM runtime: it has the best agent-framework integrations, exposes an OpenAI-compatible endpoint, and enforces schema-valid structured output via grammar-constrained decoding since v0.5.0 — essential for reliable scoring objects. vLLM is a documented upgrade path for a multi-GPU server but is overkill for single-user v1. Hardware dictates model tier: a Mac M4 Max 128GB or a 48GB+ GPU server targets the 70B-class (Qwen2.5/3 72B or Llama 3.3 70B), which is the minimum for a defensible deliverable; a 24GB GPU drops to Qwen3 32B with heavier reliance on RAG and human review to compensate. The PyMuPDF AGPL license and pre-caching requirements for air-gapped machines are notable operational details to document.

**Core technologies:**

- **Ollama 0.6.x+** (LLM runtime) — local, OpenAI-compatible, grammar-constrained JSON output; best agent-framework integration
- **Qwen3 32B / Qwen2.5-3 72B-class** (primary reasoning model) — strongest open instruction-following at runnable sizes; 70B-class is the target tier for a defensible deliverable
- **Pydantic-AI 1.x** (structured output + agent I/O contracts) — typed, validated findings/scores/citations as the default; provider-neutral; points at Ollama via OpenAI-compatible base_url
- **LanceDB 0.33.x** (embedded vector store) — single-file, zero-ops, hybrid dense+sparse search; fits single-user local tool exactly
- **Docling 2.97.x** (document parsing) — best local table/layout extraction for messy OT evidence; handles PDF/DOCX/XLSX/images fully offline
- **bge-m3 + bge-reranker-v2-m3** (embeddings + reranking) — 15-40% precision lift over embeddings alone; critical for citation-heavy standards mapping
- **SQLite via SQLModel** (traceability store) — typed findings/scores/evidence links in a single file; same Pydantic models as LLM I/O
- **FastAPI + HTMX 2.x** (web UI) — server-rendered partials, no JS build toolchain, SSE for async job progress
- **uv + ruff + pytest** (dev tooling) — current standard for new Python projects in 2025/2026

**Orchestration debate (Pydantic-AI vs LangGraph):** Pydantic-AI wins on simplicity and type-safety for a Python scripter; LangGraph wins on explicit state machines, durable checkpoints, and resumable long-running jobs. The practical resolution: use Pydantic-AI for individual agent I/O contracts and consider LangGraph for the workflow graph if resumability matters. Finalize this choice at Phase 4 when the first vertical slice reveals workflow complexity.

### Expected Features

The feature set borrows from two lineages: OT vendor professional-services deliverables (what a completed assessment looks like) and GRC control-mapping tools (how conformance is scored and traced). The entire feature tree has a hard dependency order: evidence ingestion and normalization precede asset consolidation, which precedes zone/conduit modeling, which gates network architecture analysis. RAG over standards text must exist before citation-grounded verdicts are possible, which gates scoring, which gates the report and roadmap. Human-in-the-loop adjudication gates every export. Engagement workspace isolation must exist before any real client data is loaded.

**Must have (table stakes):**
- Multi-format evidence ingestion (PDF, XLSX/CSV, plaintext configs, DOCX) — the tool's entire premise
- Evidence normalization to a common internal model (assets, flows, controls-observed, policy statements) — the keystone all analysis reads from
- Asset inventory consolidation and deduplication — required before zone/conduit modeling
- RAG index over 62443-3-3 + CSF 2.0 with clause-aware chunking — gates citation traceability, which gates defensibility
- Multi-agent control-by-control assessment organized by domain — the core analytical differentiator
- Evidence-to-control citations on every verdict (with mechanical verification) — the single most important defensibility feature
- Conformance/maturity scoring per framework (62443 SL, CSF Tier, 62443-2-1 ML) — client deliverable
- Gap identification (current vs. target) — drives the roadmap
- Human review and adjudication of every AI finding before it enters a report — non-negotiable; assessor is liable
- Narrative report (exec summary + detailed findings + risk ratings) + prioritized remediation roadmap — the deliverable chain
- Engagement workspace isolation per client — must precede real evidence loading
- DOCX/PDF export — deliverable must leave the tool in a client-presentable format
- Fully local execution — the core value proposition

**Should have (differentiators):**
- Cross-framework crosswalk (62443 SR to CSF subcategory): assess once, map everywhere — huge time-saver; deterministic lookup not LLM call
- Zone/conduit auto-proposal from diagram + inventory — biggest manual-labor reduction in a 62443 engagement; assessor confirms
- Firewall/ACL rule analysis for zone-boundary conformance — strong technical differentiator
- Consequence-driven OT-aware risk ranking (Purdue level, criticality, process consequence) — distinguishes from IT-GRC tools
- Evidence-gap detection ("you didn't give me X") — turns insufficient-evidence into an actionable collection checklist
- Confidence flagging on AI verdicts — triages human review effort

**Defer to v2+:**
- Prior-assessment delta / re-assessment mode — needs a corpus of prior Ohm AI outputs with stable control IDs
- Additional frameworks (NERC CIP, TSA, 62443-4-2) — deferred per PROJECT.md
- Network diagram VLM edge extraction — edge F1 < 0.30; defer until text-based ingestion is stable and human-confirm gate is in place
- Multi-tenant / client-facing SaaS portal — v1 is the assessor's engine

### Architecture Approach

The system is a local pipeline with a supervised multi-agent reasoning layer in the middle, separated into four horizontal layers: UI/orchestration, agent reasoning, knowledge/data (evidence corpus + standards catalog), and persistent stores. The defining architectural principle is the hard separation of deterministic plumbing from non-deterministic LLM reasoning. The crosswalk is a versioned join-table lookup in code, never an LLM call. Scoring is deterministic Python aggregating typed findings via an explicit rubric. Traceability — every report assertion walkable backward through score to finding to evidence chunk to source file/page to control ID — is a SQLite schema concern from day one, not a retrofit.

**Major components:**

1. **Standards-as-data catalog + crosswalk resolver** — versioned requirement records (62443-3-2/-3-3/-2-1 + CSF 2.0) as structured data; deterministic join-table for cross-framework projection; 62443 catalog seeded from bring-your-own licensed copy or authored rubric (no verbatim text shipped)
2. **Evidence pipeline** — ingest to Docling parse/normalize to clause-aware chunk to embed (bge-m3) to LanceDB; reranker (bge-reranker-v2-m3) at retrieval time; deterministic, testable independently of agents
3. **Traceability data model** — SQLite schema: assessments, findings (with evidence span, cited clause ID + version, model/quant/corpus version/prompt template hash, timestamp), scores, jobs, run manifests; designed first, never retrofitted
4. **Domain analyst agents** — one agent per assessment domain with a uniform contract: analyze(corpus_slice, catalog_slice) returns list[Finding]; structured output via Pydantic-AI + Ollama grammar-constrained decoding
5. **Supervisor / workflow orchestrator** — code-controlled handoffs, not emergent agent chat; LangGraph preferred for durable checkpoints
6. **Scoring engine** — deterministic Python aggregation of typed findings; LLM involvement only for ambiguous single-control judgments, never for aggregate math
7. **Report-writer agent** — LLM for narrative prose; deterministic templates for structure, citations, and roadmap; consumes adjudicated findings only
8. **FastAPI backend + SSE job orchestration** — POST /assessments returns job_id immediately; SSE for progress; LangGraph checkpointing for resumable runs
9. **Local web UI (HTMX)** — built last on a stable API contract

### Critical Pitfalls

1. **IEC 62443 copyright/licensing (BLOCKING architectural decision)** — IEC/ISA 62443 is paywalled and copyrighted; ISA explicitly prohibits entering its IP into AI tools without written permission; embedding verbatim text is a copyright violation regardless of locality. Resolution before building the 62443 RAG path: bring-your-own-licensed-copy plus authored paraphrased rubric; ship zero verbatim 62443 text; NIST CSF 2.0 is public domain and safe.

2. **Fabricated control mappings and citations (existential risk)** — local models hallucinate citations with authority; a confident, well-formatted wrong assessment the assessor signs is the worst-possible output. Mitigate with: citation-as-precondition (mechanically verify cited clause ID exists and quoted text matches retrieved corpus); closed-context only (abstention is a first-class output); faithfulness/entailment verification pass; confidence thresholds with tiered human-in-the-loop; eval harness with a gold set as a release gate.

3. **Non-reproducible, non-traceable assessments** — the deliverable is a liability instrument; findings without auditable chains back to evidence are indefensible. Traceability schema (finding to evidence span to clause ID + version to model/quant/prompt template/corpus version + timestamp) must be designed in the core data model phase; it cannot be retrofitted.

4. **Naive clause chunking destroys retrieval** — fixed-token chunking splits requirements from their qualifications; use structure-aware chunking on clause/requirement boundaries with clause-ID metadata and parent-document retrieval.

5. **Multi-agent drift and structured-output failures** — weak local models amplify inter-agent misalignment and context loss; unconstrained models fail JSON schema adherence 6-15% of the time causing silent finding drops. Use a deterministic orchestrator with code-controlled handoffs; grammar-constrained decoding; hard iteration and wall-clock caps; quarantine (not silent drop) on parse failure.

---

## Implications for Roadmap

Based on the combined research, a 9-phase build order emerges from the component dependency chain. Phases 1-3 are purely deterministic (no LLM calls) and produce the foundation everything else reads. Phase 4 is the first vertical slice that proves the LLM-in-the-loop pattern before scaling out. Phases 5-7 expand horizontally. Phases 8-9 wrap the working pipeline in production-grade infrastructure. The UI is last.

### Phase 1: Standards-as-Data + Crosswalk Foundation

**Rationale:** Everything else maps findings against the standards catalog; agents cannot emit valid control IDs without it. The IEC 62443 copyright decision is a prerequisite — it dictates the entire 62443 ingestion architecture and must be resolved before any code is written for that path.
**Delivers:** Versioned standards catalog (62443-3-2/-3-3/-2-1 + CSF 2.0) as queryable structured records; deterministic crosswalk resolver seeded from NIST OLIR + ISAGCA; bring-your-own-62443-copy ingest path with zero verbatim standard text shipped; authored 62443 paraphrased rubric; version pinning and ID validation against the official CSF 2.0 control list.
**Addresses features:** Cross-framework crosswalk; standards-grounded citations
**Avoids pitfalls:** Pitfall 2 (62443 copyright resolved before any code); Pitfall 4 (CSF 1.1 vs 2.0 confusion version-pinned from day one); crosswalk in code not in a prompt
**Research flag:** NEEDS RESEARCH — verify NIST OLIR 62443-3-3 reference targets CSF 2.0 not 1.1; 62443-3-2 and 62443-2-1 likely have no off-the-shelf CSF 2.0 mapping and need data-curation effort.

### Phase 2: Evidence Pipeline

**Rationale:** Domain agents are useless without a queryable evidence corpus; testable entirely independently of the agent layer.
**Delivers:** Ingest with engagement isolation; Docling-based parse/normalize for PDF/XLSX/CSV/DOCX/plaintext configs; clause-aware chunking with clause-ID metadata; bge-m3 embedding into LanceDB; bge-reranker-v2-m3 at retrieval time; retrieval eval harness.
**Uses:** Docling 2.97.x, PyMuPDF, sentence-transformers, LanceDB 0.33.x, bge-m3, bge-reranker-v2-m3, ciscoconfparse2, pandas/openpyxl, lxml
**Addresses features:** Multi-format evidence ingestion; evidence normalization; asset inventory consolidation
**Avoids pitfalls:** Pitfall 3 (clause-aware chunking); Pitfall 7 (diagram VLM — OCR extracts text labels not topology edges; human-confirm gate required); Pitfall 8 (vendor-agnostic IR for firewall/ACL configs; loud fail on unknown dialects)
**Research flag:** Standard well-documented patterns; no deep research needed. Firewall dialect adapters may need dialect-specific research at implementation.

### Phase 3: Traceability Data Model + Persistence

**Rationale:** The shared contract every subsequent component reads and writes; impossible to retrofit correctly after findings exist.
**Delivers:** SQLite schema (SQLModel): assessments, engagement workspaces, findings with evidence span + cited clause ID + version + model/quant/corpus version/prompt template hash + timestamp, scores, jobs, run manifests; per-assessment isolated vector namespaces; engagement workspace isolation.
**Uses:** SQLModel, SQLite, Pydantic v2
**Addresses features:** Evidence-to-control traceability; engagement workspace isolation; reproducibility
**Avoids pitfalls:** Pitfall 9 (non-reproducible/untraceable assessments — designed here, not retrofitted)
**Research flag:** Well-documented patterns; no research needed.

### Phase 4: One Domain Analyst End-to-End (Zones and Conduits Vertical Slice)

**Rationale:** Prove the retrieve-judge-structured-finding-score-report loop on local models before scaling to all domains. Zones and conduits (62443-3-2) is recommended as the first domain: highest OT value, exercises retrieval hardest, most directly demonstrates the tool's core differentiation. This phase establishes the eval harness (gold set of evidence to correct control mapping to correct citation) as a release gate before any other domain goes into production.
**Delivers:** Zones and conduits domain analyst agent (62443-3-2 ZCR 1-5 focus); full retrieve-to-LLM-conformance-judgment-to-Pydantic-validated-Finding emission loop; grammar-constrained structured output (Ollama); citation verification pass; eval harness with hallucinated-citation and false-conformance rate metrics; minimal scoring engine stub; mini-report for one domain.
**Uses:** Pydantic-AI 1.x (or LangGraph), Ollama 0.6.x+, Qwen3 32B or 70B-class, LanceDB retriever, SQLite findings store
**Addresses features:** Multi-agent control-by-control assessment (proven for one domain); evidence-to-control citations; conformance scoring stub
**Avoids pitfalls:** Pitfall 1 (citation verification and abstention enforced; eval harness as release gate); Pitfall 5 (deterministic pipeline with typed handoffs established before adding more agents); Pitfall 6 (constrained decoding + Pydantic validation + quarantine not drop)
**Research flag:** NEEDS RESEARCH — orchestration choice (Pydantic-AI vs LangGraph) should be finalized here. Eval harness gold-set construction for OT standards. Confirm hardware/model tier against actual reference machine.

### Phase 5: Remaining Domain Agents

**Rationale:** Replicate the proven pattern from Phase 4 across all assessment domains. Adding a domain is adding a module to agents/domains/; no graph rewiring required.
**Delivers:** Domain analyst agents for: access control (62443-3-3 FR1/FR2); asset management (ID.AM, ZCR 1); vulnerability/patch management (ZCR 5, FR3, ID.RA, PR.PS); detection/monitoring (FR6, DE categories); incident response (FR6, RS, RC); security program/governance (62443-2-1 ML 1-3, CSF Govern).
**Addresses features:** Full multi-agent control-by-control assessment across all domains; 62443-2-1 maturity scoring; complete CSF 2.0 coverage including Govern
**Avoids pitfalls:** Pitfall 5 (each domain is single-responsibility, non-overlapping; deterministic orchestrator)
**Research flag:** Well-documented patterns after Phase 4 proves the template.

### Phase 6: Scoring Engine + Cross-Framework Crosswalk Projection

**Rationale:** Deterministic aggregation of findings into conformance scores; crosswalk projection so every finding carries both 62443 and CSF IDs. Needs at least two domains producing findings before aggregation is meaningful.
**Delivers:** Deterministic scoring engine (62443-3-3 SL per zone, CSF Tier, 62443-2-1 ML) aggregating typed findings via explicit rubric; gap identification; crosswalk resolver projecting every finding onto both frameworks; consequence-driven OT-aware risk ranking.
**Addresses features:** Conformance/maturity scoring; gap identification; cross-framework crosswalk; consequence-driven risk ranking
**Avoids pitfalls:** Scoring is deterministic Python not LLM arithmetic; scores decompose to per-control findings with cited evidence
**Research flag:** Standard patterns for rule-based aggregation; no research needed.

### Phase 7: Report-Writer + Remediation Roadmap

**Rationale:** Last reasoning component; consumes adjudicated findings + scores + crosswalk; requires a stable finding schema and human-in-the-loop gate.
**Delivers:** Narrative assessment report (exec summary + detailed findings with OT-aware risk ratings + methodology); prioritized remediation roadmap (effort/impact ranking, phased timelines, finding to remediation to control closure traceability); DOCX/PDF export; human review/adjudication UI (accept/edit/reject per finding) gates all export; evidence-gap detection surfacing.
**Uses:** Jinja2, WeasyPrint (or Typst), Ollama for narrative prose
**Addresses features:** Narrative report; exec summary; detailed findings; remediation roadmap; human review/adjudication; DOCX/PDF export; evidence-gap detection; confidence flagging
**Avoids pitfalls:** Pitfall 1 (human-in-the-loop gates every finding before report); Pitfall 9 (every report assertion links to finding to evidence to clause)
**Research flag:** Standard templating patterns; no research needed. LLM narrative quality may need prompt engineering iteration.

### Phase 8: Async Job Orchestration + SSE Progress

**Rationale:** Wrap the working pipeline in production-grade async infrastructure after the pipeline works end-to-end.
**Delivers:** FastAPI async job manager; POST /assessments returns job_id immediately; SSE progress streaming per-domain; LangGraph checkpointing for resumable runs; hard wall-clock and iteration caps with explicit incomplete status.
**Addresses features:** Local web UI progress feedback; resumable assessments; async runs
**Avoids pitfalls:** Synchronous assessment request anti-pattern; hard caps on agent iterations
**Research flag:** FastAPI SSE and background tasks are well-documented; LangGraph checkpointing implementation needs specific lookup.

### Phase 9: Local Web UI

**Rationale:** Thin layer over a stable, tested backend; built last so it does not constrain the API contract.
**Delivers:** HTMX/Jinja2 web UI: evidence upload, engagement configuration, assessment progress view, findings review/edit/approve interface, score dashboards, report/roadmap export; engagement workspace management.
**Uses:** FastAPI + HTMX 2.x + Jinja2
**Addresses features:** Local web UI; full review workflow
**Avoids pitfalls:** UX pitfalls — scores show grounding confidence; drill-down from score to evidence; abstention surfaced as a visible normal outcome; no one-shot generate-and-export without review
**Research flag:** Standard FastAPI+HTMX patterns; no research needed.

---

### Phase Ordering Rationale

- Standards catalog first because agents cannot emit valid control IDs without it, and the IEC 62443 copyright decision is a prerequisite that cannot be deferred without creating rework.
- Evidence pipeline second because it is independent of agents and produces something testable before the LLM layer is added.
- Traceability data model third because it is the shared contract for all subsequent components and is nearly impossible to retrofit after findings exist.
- One vertical slice fourth because it proves the LLM-in-the-loop pattern and establishes the eval harness as a release gate before any other domain runs in production.
- Remaining domains fifth because they replicate a proven pattern; adding a domain is adding a module not a new architectural concept.
- Scoring sixth because it needs findings from at least two domains to be meaningful.
- Report/roadmap seventh because it is the last reasoning component and consumes all upstream outputs.
- Async infrastructure eighth because it wraps a working pipeline with a stable contract.
- UI last because it is the cheapest to change and only makes sense when the backend contract is stable.

### Research Flags

**Needs research during planning:**
- **Phase 1:** NIST OLIR CSF version verification — the published 62443-3-3 OLIR reference may target CSF 1.1 not 2.0. 62443-3-2 and 62443-2-1 likely have no off-the-shelf CSF 2.0 mapping; budget for data-curation effort by Rick as domain expert.
- **Phase 4:** Orchestration choice finalization (Pydantic-AI vs LangGraph); hardware/model tier confirmation; eval harness gold-set construction methodology.

**Standard patterns (no research needed):**
- **Phase 2:** RAG ingestion, chunking, embedding, reranking — well-documented; ciscoconfparse2 and Docling have clear documentation.
- **Phase 3:** SQLModel + SQLite traceability patterns are standard.
- **Phases 5, 6, 7, 9:** Replicate proven patterns from earlier phases.
- **Phase 8:** FastAPI SSE + background tasks are well-documented; only LangGraph checkpointing needs specific lookup.

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Verified against PyPI + official docs; model quality tradeoffs MEDIUM-HIGH (hardware-dependent, rapidly moving) |
| Features | HIGH | Standards structure verified against primary IEC/NIST sources; commercial deliverable patterns verified via vendor docs + practitioner sources |
| Architecture | MEDIUM-HIGH | Pipeline topology and component patterns HIGH; crosswalk source version (CSF 1.1 vs 2.0 from NIST OLIR) MEDIUM — needs verification before Phase 1 |
| Pitfalls | HIGH | Copyright/licensing from primary ISA/IEC sources; hallucination/RAG from multiple peer-reviewed sources; diagram VLM limits from arXiv benchmarks |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **IEC 62443 copyright legal review:** The bring-your-own-licensed-copy approach and the authored-rubric approach are both reasonable mitigations, but ISA's terms for AI ingestion may have evolved. Get an explicit legal read before shipping any 62443-derived rubric commercially.
- **NIST OLIR crosswalk version:** The NIST OLIR catalog entry for the 62443-3-3 to CSF informative reference (referenceId=101) historically targeted CSF 1.1. Verify at https://csrc.nist.gov/projects/olir/informative-reference-catalog/details?referenceId=101 before building the crosswalk seeder. If it is still 1.1, apply NIST's published 1.1 to 2.0 transition mapping.
- **62443-3-2 and 62443-2-1 CSF 2.0 crosswalk gaps:** No off-the-shelf machine-readable mapping may exist for zones/conduits (3-2) or program maturity (2-1) to CSF 2.0 subcategories. Budget for Rick's domain-expert curation of these entries as a distinct data-curation task in Phase 1 planning.
- **Orchestration final choice (Pydantic-AI vs LangGraph):** Defer the final call to Phase 4 when the first vertical slice reveals workflow complexity and whether durable checkpointing is a v1 requirement.
- **Reference hardware:** The hardware target drives model tier drives RAG-dependency-level drives quality expectations. Confirm the reference machine before Phase 4 planning.
- **Local model quality ceiling:** Even at 70B-class, local models are weaker than frontier APIs. The eval harness (Phase 4) will produce the first empirical data on actual hallucinated-citation rate; be prepared to tighten the RAG pipeline or adjust human-review thresholds based on what the gold set reveals.

---

## Sources

### Primary (HIGH confidence)
- IEC 62443-3-2, -3-3, -2-1 (ISA/IEC primary standards + previews) — standards structure, ZCR steps, SRs, FRs, maturity levels
- NIST CSF 2.0 (NIST.CSWP.29.pdf) — 6 functions, 22 categories, 106 subcategories, 4 tiers
- NIST OLIR catalog + CSF Reference Tool — machine-readable CSF 2.0 subcategories, informative references
- ISA/ISAGCA — 62443 IP/AI ingestion policy, free crosswalk resources
- PyPI JSON API — verified current versions for all core libraries
- Pydantic-AI docs (ai.pydantic.dev) — structured output patterns, Ollama/OpenAI-compatible config
- Docling (arXiv 2501.17887) — local document parsing benchmarks
- IEC 62443-2-1 Ed. 2.0 2024 sample — copyright notice confirming paywalled status
- arXiv 2502.04389 — VLM topology edge extraction benchmarks (F1 < 0.30)
- arXiv 2503.13657 — multi-agent LLM failure modes and rates

### Secondary (MEDIUM confidence)
- Red Hat vLLM vs Ollama comparison — runtime tradeoff analysis
- Qwen3 technical report (arXiv 2505.09388) — model quality benchmarks
- willitrunai.com M4 Max 128GB benchmarks — Apple Silicon 70B inference speed
- InsiderLLM Best Local LLMs for RAG 2026 — model/VRAM tradeoffs
- Speakeasy AI agent framework comparison 2026 — LangGraph vs Pydantic-AI vs CrewAI
- NIST OLIR 62443-3-3 to CSF mapping (referenceId=101) — crosswalk sourcing (CSF version unverified)
- Shieldworkz NIST CSF 2.0 to IEC 62443 mapping — crosswalk completeness assessment
- MachineLearningMastery + AIMultiple reranker benchmarks — bge-reranker-v2-m3 precision lift

### Tertiary (LOW confidence — validate during implementation)
- Local model quality ceiling on dense standards reasoning — synthesized from multiple MEDIUM sources; empirical validation required via eval harness
- Ollama MLX speed advantage on Apple Silicon (30-50%) — vendor and community estimates; measure on actual hardware

---
*Research completed: 2026-06-05*
*Ready for roadmap: yes*
