# Architecture Research

**Domain:** Local-first, multi-agent OT/ICS cybersecurity assessment tool (document analysis → conformance scoring → report generation)
**Researched:** 2026-06-05
**Confidence:** MEDIUM-HIGH (stack/topology patterns HIGH; the authoritative 62443↔CSF crosswalk source is MEDIUM — see Pitfalls)

## Standard Architecture

The system is a **local pipeline with a supervised multi-agent reasoning layer in the middle.** Think of it as four horizontal layers: a UI/orchestration boundary on top, an agent layer, a knowledge/data layer (evidence corpus + standards catalog), and persistent stores at the bottom. The defining constraint — *nothing leaves the machine* — means every box runs on localhost: local LLM inference (Ollama), a local embedded vector store, a local SQLite/document store, and a local web server.

The single most important architectural decision is to **separate deterministic data plumbing (ingest, parse, chunk, embed, score arithmetic, report assembly) from non-deterministic LLM reasoning (domain analysis, finding extraction, narrative writing).** Local models are weaker at dense citation-heavy reasoning; the architecture compensates by doing as much as possible deterministically and constraining the LLM's job to "given this evidence and this control, produce a structured finding." Scoring math, traceability, and crosswalk lookups must NOT live inside an LLM prompt.

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                         LOCAL WEB UI (browser, localhost)              │
│   Upload evidence · Configure assessment · Watch progress · Review     │
│   findings · Export report + remediation roadmap                       │
└───────────────────────────────┬──────────────────────────────────────┘
                    HTTP (sync) + SSE (async job progress)
┌───────────────────────────────┴──────────────────────────────────────┐
│                    BACKEND API + JOB ORCHESTRATOR (FastAPI)            │
│   POST /assessments (start job) → returns job_id immediately           │
│   GET  /assessments/{id}/events (SSE progress stream)                  │
│   GET  /findings, /scores, /report  (sync reads of persisted results)  │
└───────────────────────────────┬──────────────────────────────────────┘
                                 │ runs long-lived assessment job
┌───────────────────────────────┴──────────────────────────────────────┐
│                      AGENT LAYER (LangGraph graph)                     │
│  ┌──────────────┐                                                      │
│  │  SUPERVISOR  │  routes domains, fans out, gathers, sequences        │
│  └──────┬───────┘                                                      │
│         │ fan-out (parallel-capable, but serialized for local GPU)     │
│  ┌──────┴───────────────────────────────────────────────┐            │
│  │ DOMAIN ANALYST AGENTS (one per assessment domain)     │            │
│  │  • Network Arch / Zones & Conduits  (62443-3-2)       │            │
│  │  • System Security Requirements      (62443-3-3)      │            │
│  │  • Access Control                                      │            │
│  │  • Asset Management                                    │            │
│  │  • Incident Response                                   │            │
│  │  • Security Program / Governance     (62443-2-1)      │            │
│  └──────┬───────────────────────────────────────────────┘            │
│         │ each emits structured Findings (→evidence, →control IDs)    │
│  ┌──────┴────────┐   ┌──────────────┐   ┌──────────────────┐         │
│  │ SCORING AGENT │   │ CROSSWALK     │   │ REPORT-WRITER     │        │
│  │ (mostly       │   │ RESOLVER      │   │ AGENT (narrative  │        │
│  │ deterministic)│   │ (deterministic│   │ + remediation)    │        │
│  └───────────────┘   │ lookup, NOT   │   └──────────────────┘         │
│                      │ an LLM)       │                                 │
│                      └──────────────┘                                  │
└───────────────────────────────┬──────────────────────────────────────┘
        ▲ retrieval                       ▲ control lookups
┌───────┴──────────────────┐   ┌──────────┴───────────────────────────┐
│   EVIDENCE PIPELINE       │   │   STANDARDS-AS-DATA (control catalog)  │
│  ingest → parse/normalize │   │  62443-3-2/-3-3/-2-1 requirements +    │
│  → chunk → embed          │   │  NIST CSF 2.0 subcategories +          │
│  (Docling + embed model)  │   │  62443↔CSF crosswalk table             │
└───────┬──────────────────┘   └──────────┬────────────────────────────┘
        │                                  │
┌───────┴──────────────────────────────────┴───────────────────────────┐
│                          PERSISTENT STORES (local disk)                │
│  Vector store (LanceDB) · Relational store (SQLite: assessments,       │
│  findings, scores, traceability, jobs) · File blob store (raw uploads) │
│  Local LLM runtime (Ollama)                                            │
└───────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Web UI | Upload, configure, watch progress, review/export | Local SPA or server-rendered (HTMX/Jinja or React) on FastAPI; SSE client |
| Backend API + Job Orchestrator | Accept jobs, run them async, stream progress, serve persisted results | FastAPI; async job started as a background task/worker, `job_id` returned immediately |
| Supervisor agent | Decide which domains to run, fan out, collect findings, drive the score→report sequence | LangGraph supervisor node |
| Domain analyst agents | For their domain: retrieve evidence, judge conformance per control, emit structured findings | LangGraph node per domain, PydanticAI-validated output, Ollama model |
| Intake/Normalization (Evidence Pipeline) | Turn heterogeneous files into normalized, chunked, embedded, queryable evidence | Docling parse → normalize → chunk → embed → LanceDB |
| Standards Catalog | Hold 62443 + CSF requirements as structured, queryable data | SQLite tables (+ embedded text for RAG); seeded once |
| Crosswalk Resolver | Map any control ID to its counterpart(s) across frameworks | Deterministic join table lookup — **never an LLM call** |
| Scoring agent/engine | Aggregate findings into conformance/maturity scores per control/domain/framework | Deterministic Python (rules) with optional LLM only for ambiguous judgment calls |
| Report-writer agent | Turn structured findings + scores into narrative report + remediation roadmap | LLM for prose, deterministic templates for structure/citations |
| Persistent stores | Durable assessment state, traceability, vectors, raw files | SQLite + LanceDB + filesystem |

## Recommended Project Structure

```
ohm_ai/
├── api/                      # FastAPI app — the UI↔agent boundary
│   ├── main.py               # app, routes, SSE endpoint
│   ├── jobs.py               # async job manager (start, status, progress queue)
│   └── schemas.py            # request/response Pydantic models
├── agents/                   # the multi-agent reasoning layer
│   ├── graph.py              # LangGraph graph wiring (supervisor + nodes)
│   ├── supervisor.py         # routing / fan-out / sequencing
│   ├── domains/              # one module per assessment domain
│   │   ├── base.py           # shared DomainAnalyst contract
│   │   ├── zones_conduits.py # 62443-3-2 focus
│   │   ├── system_sr.py      # 62443-3-3 focus
│   │   ├── access_control.py
│   │   ├── asset_mgmt.py
│   │   ├── incident_response.py
│   │   └── governance.py     # 62443-2-1 / CSF Govern
│   ├── scoring.py            # deterministic scoring engine (+ minimal LLM)
│   └── reporter.py           # narrative + remediation roadmap generation
├── evidence/                 # evidence pipeline (deterministic)
│   ├── ingest.py             # accept/register raw files
│   ├── parse.py              # Docling-based parse/normalize (PDF/XLSX/configs)
│   ├── chunk.py              # chunking + metadata tagging
│   ├── embed.py              # local embedding model
│   └── retriever.py          # query interface used by domain agents
├── standards/                # standards-as-data
│   ├── catalog.py            # control catalog model + query API
│   ├── crosswalk.py          # deterministic 62443↔CSF resolver
│   └── data/                 # seeded catalog + crosswalk (versioned)
│       ├── 62443_3_2.json
│       ├── 62443_3_3.json
│       ├── 62443_2_1.json
│       ├── nist_csf_2_0.json
│       └── crosswalk.json
├── models/                   # SQLAlchemy/Pydantic data model
│   ├── assessment.py         # assessment, job
│   ├── finding.py            # finding → evidence → control → score links
│   └── score.py
├── llm/                      # local model adapters
│   └── ollama_client.py
├── store/                    # persistence wiring (SQLite, LanceDB, blobs)
└── web/                      # UI assets (templates or SPA build)
```

### Structure Rationale

- **`agents/domains/` mirrors the assessment domains 1:1** — this is the project's core organizing principle (PROJECT.md decision) and maps cleanly onto how an assessor reasons. Adding a domain = adding a module, not rewiring the graph.
- **`evidence/` and `standards/` are deliberately outside `agents/`** — they are deterministic services the agents *call*. This enforces the "deterministic plumbing vs. LLM reasoning" split that protects against weak local-model reasoning.
- **`standards/crosswalk.py` is its own module, never embedded in an agent prompt** — the crosswalk is reference data; resolving it in code keeps mappings auditable and defensible (load-bearing for a consulting deliverable).
- **`models/` centralizes the traceability data model** so finding→evidence→control→score links are a first-class schema, not an emergent property of prompts.

## Architectural Patterns

### Pattern 1: Supervisor + Domain Analyst (multi-agent by domain)

**What:** A supervisor agent owns the workflow graph; each domain is a node with a uniform contract (`analyze(corpus, catalog_slice) -> list[Finding]`). The supervisor fans out to domains, collects findings, then sequences scoring → reporting.
**When to use:** When work decomposes cleanly by domain (it does here) and you want each domain independently testable and improvable.
**Trade-offs:** LangGraph is more verbose than CrewAI for simple flows, but its explicit state/checkpointing is exactly what a long-running, resumable, inspectable assessment job needs. CrewAI is faster to prototype but lacks checkpointing and fine-grained control over agent I/O — wrong fit for a defensible, resumable pipeline.

**Example:**
```python
# uniform domain contract — every analyst returns validated Findings
class Finding(BaseModel):
    domain: str
    control_ids: list[str]      # native 62443 or CSF IDs
    evidence_chunk_ids: list[str]
    conformance: Literal["conformant", "partial", "gap", "not_applicable", "insufficient_evidence"]
    rationale: str
    confidence: float
```

### Pattern 2: Standards-as-Data with deterministic crosswalk resolution

**What:** Represent every requirement (62443-3-2 zones/conduits & target SLs, 62443-3-3 SRs SL1–4, 62443-2-1 program elements/maturity, CSF 2.0 subcategories) as structured records with a stable ID, text, and metadata. A separate join table maps native IDs across frameworks. Agents emit findings against *one* framework's native IDs; the resolver projects every finding onto the *other* framework deterministically.
**When to use:** Always, for any conformance tool. The catalog and crosswalk are reference data that must be versioned, auditable, and identical across runs.
**Trade-offs:** Requires upfront seeding effort (and licensing care — standards text is copyrighted; store IDs/structure + your own paraphrase + retrievable excerpts, not full reproductions). Pays off in defensibility and report citation quality.

**Example:**
```python
# crosswalk is a lookup, not a prompt
def to_csf(control_id: str) -> list[str]:
    return CROSSWALK.get(control_id, [])   # 62443 SR 1.1 -> ["PR.AA-01", ...]
```

### Pattern 3: Async job + SSE progress (sync reads, async run)

**What:** Starting an assessment is a long-running job. `POST /assessments` enqueues it and returns a `job_id` instantly; the UI subscribes to `GET /assessments/{id}/events` (SSE) for per-domain progress; finished results are read with ordinary sync GET endpoints.
**When to use:** Any single-user local app where one operation (the full agent run on local models) takes minutes. SSE is simpler than WebSockets for one-directional server→client progress.
**Trade-offs:** Need a small job manager + an `asyncio.Queue` mailbox per job. For a single-user tool, an in-process background task is sufficient — no Celery/Redis required. Add LangGraph checkpointing so a crashed/cancelled run can resume rather than restart.

## Data Flow

### Assessment Run Flow

```
[User uploads evidence + clicks "Run assessment"]
        ↓
POST /assessments  ──→ job created, job_id returned (sync)
        ↓ (async background job begins)
EVIDENCE PIPELINE: ingest → parse (Docling) → normalize → chunk → embed → LanceDB
        ↓
SUPERVISOR fans out to DOMAIN ANALYSTS
        ↓  (each domain)
  retrieve relevant chunks (RAG) + load catalog slice for its controls
        ↓
  LLM judges conformance per control → emits structured Findings
        ↓
SCORING ENGINE aggregates findings → control/domain/framework scores (deterministic)
        ↓
CROSSWALK RESOLVER projects every finding/score onto BOTH 62443 and CSF (deterministic)
        ↓
REPORT-WRITER composes narrative report + prioritized remediation roadmap
        ↓
persist to SQLite; emit "complete" over SSE
        ↓
[User reviews findings/scores, exports report]   ← served by sync GET endpoints
```

### Traceability Data Flow (the spine of the tool)

```
Evidence chunk ──(referenced by)──► Finding ──(maps to)──► Control ID
                                       │                      │
                                       │              (crosswalk)
                                       ▼                      ▼
                                     Score  ◄──(aggregates)── per-control judgments
                                       │
                                       ▼
                              Report citation (finding + evidence + control + score)
```

Every assertion in the final report must be walkable backward: report claim → score → finding → evidence chunk → source file/page → control ID (in both frameworks). This chain is a SQLite schema concern, not a prompt concern.

### Key Data Flows

1. **Evidence retrieval:** Domain agent queries `retriever` with domain-scoped semantic + metadata filters (e.g., document type = firewall config) → gets ranked chunks → feeds them as grounded context to the LLM. Metadata filtering (doc type, Purdue level, asset) sharpens weak-model accuracy.
2. **Dual-framework emission:** Agents emit findings against whichever framework's native IDs are most natural for the domain (zones/conduits → 62443-3-2; governance → either), then the deterministic resolver guarantees every finding also carries its CSF (and/or 62443) counterpart. Agents never reason about the crosswalk themselves.

## Recommended Stack (architecture-relevant choices)

| Concern | Recommendation | Why |
|---------|---------------|-----|
| Agent orchestration | **LangGraph** | Explicit state, checkpointing, resumable long jobs, fine-grained control; supports Ollama. CrewAI is faster to prototype but lacks checkpointing. |
| Structured LLM output | **PydanticAI** patterns / Pydantic schemas | Validate findings into typed objects; critical for traceability and for catching weak-model malformed output. |
| Local inference | **Ollama** | Mandated local; broad model support; simple HTTP API. |
| Document parsing | **Docling** (IBM, local) | Local PDF/DOCX/XLSX/image parsing with strong table + layout extraction and OCR — fits messy OT evidence and the no-cloud constraint. Use Camelot/Tabula as a fallback for stubborn tables. |
| Vector store | **LanceDB** | Embedded, serverless, disk-based (handles corpora > RAM), built-in hybrid (vector + full-text + SQL filter) — ideal for metadata-filtered RAG with zero infra. Chroma is fine for an early prototype but LanceDB scales better with no added ops. |
| Relational/traceability store | **SQLite** | Single-user, local, zero-config, durable; perfect for assessments/findings/scores/jobs. |
| Web backend | **FastAPI** | Async jobs + SSE, Pydantic-native. |

## Scaling Considerations

This is explicitly a **single-user, single-machine tool** (PROJECT.md), so traditional "users" scaling does not apply. The real scaling axes are *evidence volume per assessment* and *number of stored assessments*.

| Scale | Architecture Adjustments |
|-------|--------------------------|
| Small assessment (tens of docs) | In-memory Chroma/LanceDB, in-process background job — no tuning needed |
| Large assessment (hundreds of docs, scan exports) | LanceDB disk format earns its keep; chunk aggressively; metadata-filter retrieval to keep prompts small for weak local models |
| Many historical assessments | Namespace vectors per assessment; keep SQLite per-project or partition by assessment_id; archive blobs |

### Scaling Priorities

1. **First bottleneck: local LLM throughput.** The agent run dominates wall-clock time. Mitigate by serializing GPU-bound domain agents (don't truly parallelize on one GPU), keeping retrieved context tight, and checkpointing so reruns are incremental.
2. **Second bottleneck: retrieval quality on weak models.** If findings are noisy, the fix is better chunking + metadata filtering + tighter per-control prompts — not a bigger model. Invest in the evidence pipeline before the agents.

## Anti-Patterns

### Anti-Pattern 1: Asking the LLM to do the crosswalk

**What people do:** Prompt the model with "map this finding to NIST CSF."
**Why it's wrong:** Mappings become non-deterministic, unauditable, and wrong — fatal for a defensible consulting deliverable, and worse on weak local models.
**Do this instead:** Store the crosswalk as versioned reference data and resolve it in code (`standards/crosswalk.py`).

### Anti-Pattern 2: One mega-agent with a giant prompt

**What people do:** Stuff all standards + all evidence + "produce the assessment" into a single prompt.
**Why it's wrong:** Blows context, buries weak local models, destroys traceability, and makes failures all-or-nothing.
**Do this instead:** Domain-scoped agents with per-control, retrieval-grounded prompts and structured outputs.

### Anti-Pattern 3: Scoring inside the LLM

**What people do:** Let the model output the final numeric scores/maturity levels.
**Why it's wrong:** Scores must be reproducible and explainable from findings; LLM arithmetic/rubric application drifts.
**Do this instead:** Deterministic scoring engine that aggregates structured findings via an explicit rubric; use the LLM only to *judge* a single control's conformance, not to *compute* aggregate scores.

### Anti-Pattern 4: Synchronous assessment request

**What people do:** Run the whole agent pipeline inside the HTTP request.
**Why it's wrong:** Minutes-long requests, timeouts, no progress, no resumability.
**Do this instead:** Async job + `job_id` + SSE progress; LangGraph checkpointing for resume.

### Anti-Pattern 5: Reproducing copyrighted standards text wholesale

**What people do:** Paste full 62443/CSF text into the catalog and reports.
**Why it's wrong:** Licensing exposure for a commercial consulting asset.
**Do this instead:** Store control IDs + structure + your own summaries; keep retrievable excerpts internal; cite, don't reproduce, in deliverables.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Ollama | Local HTTP (localhost) | The only "external" runtime; still on-machine. Pin model versions for reproducible assessments. |
| NIST OLIR / ISAGCA crosswalk source | One-time offline data acquisition → seed `crosswalk.json` | NOT a runtime dependency — download/curate once, version it, ship it. See Pitfall below. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| UI ↔ Backend | HTTP (sync reads) + SSE (async progress) | SSE over WebSocket for single-direction progress |
| Backend ↔ Agent layer | In-process function call starting a background job | No network hop; job manager mediates |
| Domain agents ↔ Evidence pipeline | `retriever` query API | Agents never touch the vector store directly |
| Domain agents ↔ Standards catalog | `catalog` query API; crosswalk via resolver only | Agents emit native IDs; resolver does projection |
| Scoring/Report ↔ findings | Read structured Findings from SQLite | Deterministic consumers of validated data |

## Crosswalk Approach (quality-gate item — read carefully)

**Approach:** Treat the 62443↔NIST CSF mapping as **versioned reference data resolved deterministically in code**, seeded from an authoritative source, never inferred by the LLM.

**Sourcing the mapping (confidence: MEDIUM — verify before building):**
- **NIST OLIR (National Online Informative References)** publishes machine-readable (JSON/Excel) informative references for CSF, downloadable via the CSRC OLIR catalog and a bulk JSON endpoint. Historically an ISA/IEC 62443-3-3 → CSF reference exists (catalog detail referenceId=101), **but it may be mapped to CSF 1.1, not CSF 2.0.** PROJECT.md requires CSF 2.0 (incl. Govern), so you must confirm the version. NIST's published CSF-1.1→CSF-2.0 transition mapping can bridge an older 62443→1.1 reference up to 2.0 if needed.
- **ISA Global Cybersecurity Alliance (ISAGCA)** publishes free 62443↔CSF crosswalk resources — a second authoritative source to cross-check.
- For 62443-3-2 (zones/conduits/risk) and the 2024 restructured 62443-2-1 (Security Program Elements + maturity), expect **partial or no off-the-shelf CSF 2.0 mapping**; budget for assessor-curated entries reviewed by Rick, stored in the same versioned `crosswalk.json`.

**Recommendation:** Seed `crosswalk.json` from OLIR (62443-3-3) + ISAGCA, normalize to CSF 2.0 subcategory IDs, then hand-fill -3-2/-2-1 gaps with expert review. Version the file and record its provenance per row (`source`, `csf_version`) so report citations are defensible. This is a data-curation phase in its own right, distinct from building the resolver code.

## Suggested Build Order (component dependency chain)

Dependencies dictate a clear order. Each step produces something testable before the next.

1. **Standards-as-data (catalog + crosswalk schema)** — everything maps against it; nothing else can emit valid findings without it. Build the catalog model, seed 62443/CSF records, and stand up the deterministic crosswalk resolver early. (Crosswalk *data curation* can proceed in parallel as it's research-heavy.)
2. **Evidence pipeline (ingest → parse → chunk → embed → retrieve)** — independent of agents; testable on its own with sample OT docs. Domain agents are useless without it.
3. **Data model + persistence (assessments, findings, scores, traceability, jobs)** — the shared contract every later component reads/writes.
4. **One domain analyst end-to-end** (recommend zones & conduits, 62443-3-2 — highest OT value, exercises retrieval hardest) — proves the retrieve→judge→structured-finding loop on local models before scaling out.
5. **Supervisor + remaining domain agents** — replicate the proven pattern across domains.
6. **Scoring engine (deterministic)** — consumes findings; needs the data model + at least one domain producing findings.
7. **Report-writer + remediation roadmap** — last reasoning component; consumes findings + scores + crosswalk.
8. **Backend job orchestration + SSE** — wrap the working pipeline in async jobs with progress + checkpointing.
9. **Local web UI** — thin layer over a working, testable backend; build last so the API contract is stable.

Rationale: standards and evidence are foundational and independent (can be built in parallel); the data model is the shared spine; prove ONE vertical slice (1 domain → finding → score → mini-report) before going wide; UI is intentionally last because it's the cheapest to change and most dependent on stable contracts.

## Sources

- LangGraph vs CrewAI vs PydanticAI orchestration comparison — https://www.speakeasy.com/blog/ai-agent-framework-comparison (MEDIUM)
- ZenML, LangGraph alternatives / orchestration trade-offs — https://www.zenml.io/blog/langgraph-alternatives (MEDIUM)
- CrewAI framework (Ollama/local support) — https://github.com/crewAIInc/crewAI (HIGH)
- IEC 62443 ↔ NIST CSF mapping concept + SR/PR examples — https://iotsecurityinstitute.com/iotsec/iot-security-institute-cyber-security-articles/97-mapping-isa-iec-62443-to-nist-cybersecurity-framework-csf (MEDIUM)
- Mapping NIST CSF 2.0 ↔ IEC 62443 (incl. 62443-2-1:2024 SPEs/maturity) — https://shieldworkz.com/blogs/mapping-nist-csf-2.0-to-iec-62443-a-practical-framework-for-industrial-ot-security (MEDIUM)
- NIST OLIR Informative Reference catalog (62443-3-3 reference detail) — https://csrc.nist.gov/projects/olir/informative-reference-catalog/details?referenceId=101 (HIGH for existence; version of CSF target UNVERIFIED)
- NIST CSF 2.0 informative references + machine-readable downloads — https://www.nist.gov/cyberframework/informative-references (HIGH)
- NIST CSF 2.0 bulk JSON download endpoint — https://csrc.nist.gov/extensions/nudp/services/json/csf/download?olirids=all (HIGH)
- ISA/IEC 62443 series + ISAGCA free resources — https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards (HIGH)
- Docling (IBM) local document parsing — https://arxiv.org/pdf/2501.17887 and https://unstructured.io/blog/how-to-process-pdf-in-python (HIGH)
- Vector DB comparison (LanceDB vs Chroma vs Qdrant) — https://4xxi.com/articles/vector-database-comparison/ and https://aicoolies.com/comparisons/lancedb-vs-chromadb (MEDIUM)
- FastAPI background tasks + SSE for long-running jobs — https://dev.to/zachary62/build-an-llm-web-app-in-python-from-scratch-part-4-fastapi-background-tasks-sse-21g4 (MEDIUM)

---
*Architecture research for: local-first multi-agent OT/ICS cybersecurity assessment tool*
*Researched: 2026-06-05*
