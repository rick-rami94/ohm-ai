# Phase 4: Zones & Conduits Vertical Slice (RAG + Grounded Agent + Eval Gate) - Context

**Gathered:** 2026-06-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Prove the **full LLM-in-the-loop assessment loop end-to-end on local models for ONE domain**
(zones & conduits, IEC 62443-3-2) and stand up the **gold-set eval harness as a release gate**
before any other domain runs:

```
retrieve (RAG over standards) → reason (grounded, closed-context) → emit validated Finding
  → mechanically verify citation → abstain-or-judge → per-zone conformance stub → mini-report
```

This is the first phase that introduces non-deterministic LLM reasoning. Everything before it
(Phases 1–3) is deterministic plumbing. The phase's job is to **prove the contract** — grounding,
citation verification, abstention, and an empirical eval gate — on a single domain so Phase 5 can
replicate a *proven* pattern instead of an unproven one.

**In scope (RAG-01..04, ASMT-04, ASMT-06, QUAL-04):**
- A local vector index over the **standards corpus** (Phase 1 authored rubric + public CSF 2.0) with
  clause-aware chunking, plus retrieval + reranking
- A **zones & conduits domain agent** (Pydantic-AI) that grounds findings only in retrieved standards
  text, emits typed `Finding` objects, abstains on insufficient evidence, and carries confidence +
  evidence refs + source citations
- **Mechanical citation verification** (cited clause exists + quoted text matches a retrieved chunk)
- A **gold-set eval harness** measuring hallucinated-citation and false-conformance rates, wired as a
  **release gate** that blocks Phase 5
- A **minimal seed `Finding` + run-manifest persistence** schema and a **deterministic Markdown
  mini-report** with a per-zone conformance roll-up **stub**

**Out of scope (later phases — see Deferred Ideas):**
- Other assessment domains / 62443-3-3 system requirements / 62443-2-1 / full CSF (Phase 5)
- The real deterministic scoring engine + cross-framework projection (Phase 6)
- Human-in-the-loop adjudication UI + narrative report-writer + remediation roadmap (Phase 7)
- Async job orchestration (Phase 8) and the web UI (Phase 9)
- Full quantitative 62443-3-2 risk assessment (ZCR risk-quantification steps)
- Indexing the assessor's BYO **verbatim** licensed 62443 copy (seam only this phase)

</domain>

<decisions>
## Implementation Decisions

### Agent Stack & Model Tier
- **D-01: Pydantic-AI for the agent I/O contract; clean orchestration seam for LangGraph later.**
  Use Pydantic-AI 1.x for the typed zones & conduits agent (structured `Finding` output via Ollama
  grammar-constrained decoding). Keep the orchestration boundary clean so Phase 8 can wrap the loop in
  LangGraph **if** async/resumability demands it — do **not** introduce a LangGraph state machine now.
  (Resolves the STATE.md "orchestration choice" flag, deferred from project research to this slice.)
- **D-02: Reference machine = Ubuntu server, 96 GB system RAM, 12 GB GPU, hosted on an old Mac Pro 5,1.**
  This is the *marginal* tier in `CLAUDE.md` Hardware Guidance (12–16 GB GPU). A 70B-class "defensible
  deliverable" model is **not** runnable at usable speed here. Consequence — and this is load-bearing,
  not a caveat: RAG + reranking + strict citation verification + abstention + the eval gate + human
  review are **mandatory compensating controls**, which is exactly what this phase builds. (Resolves the
  STATE.md "confirm reference hardware/model tier" flag.)
- **D-03: Two-machine split — ML/LLM stack runs on the Ubuntu server; the Mac dev box mocks the LLM.**
  The Mac used for coding is Intel/macOS on Python 3.14, where `torch` (pulled by
  `sentence-transformers`/`docling`) has **no wheel** — it physically cannot run the embedding/reranker/
  LLM stack. Linux x86_64 *does* have torch wheels, so embeddings (bge-m3), reranker
  (bge-reranker-v2-m3), Ollama, and the real model run on the **Ubuntu server**. Mac-side unit tests
  **mock the LLM**; integration/eval runs happen on the Ubuntu box. Plans must not assume the dev box
  can execute model-dependent code.
- **D-04: Primary model = Qwen3 30B-A3B (MoE), Q4, served via Ollama.** Chosen to exploit the 96 GB
  system RAM: MoE with ~3B active params runs fast even with partial CPU offload and reasons better than
  a 14B dense at similar speed — the best fit for a 12 GB GPU + big-RAM box. *Planning/research flag:*
  confirm the exact Ollama tag, that it fits the offload comfortably, and measure offload speed on the
  Mac Pro 5,1 Westmere Xeons (which likely lack AVX2 — material to CPU-offload throughput).

### Defensibility Policy (anti-"confident-wrong-assessment")
- **D-05: Abstain on retrieval floor OR missing verified citation (both gates).** The agent emits an
  explicit "insufficient evidence" verdict if reranked retrieval is below a relevance floor (no clause
  supports the question) **or** it cannot produce a mechanically-verified citation for its verdict. Most
  conservative posture; directly mitigates the project's existential risk. (RAG-04)
- **D-06: Citation verification = clause-ID exact-exists + quote normalized-overlap; near-miss →
  quarantine.** The cited clause ID must exist exactly in the catalog; the quoted text must clear a
  normalized-overlap threshold (whitespace/punctuation/case-normalized) against a retrieved chunk.
  Borderline matches are **quarantined for human review**, never silently dropped. (RAG-03) *Threshold
  value is Claude's discretion, tuned against the gold set.*
- **D-07: Confidence = 3-level (high / medium / low) + justification.** Each finding carries a discrete
  confidence level tied to evidence strength + retrieval quality, and the agent must cite which evidence
  drove the level. Chosen over a numeric 0–1 score because it is calibratable and human-triage-friendly
  on a marginal local model. (ASMT-06)
- **D-08: Abstentions + low-confidence findings → evidence-gap checklist (first-class output).** They are
  never silently dropped; they surface as a "needs human review / evidence you didn't provide" list,
  turning abstention into an actionable collection signal.

### Eval Harness & Release Gate (QUAL-04)
- **D-09: Gold set is hand-authored by Rick (domain expert), built on Phase 2 evidence fixtures.** Each
  case = (evidence slice → expected finding + expected clause citation + expected verdict). Ground truth
  is human-signed because the assessor is liable. The authoring tasks are `autonomous: false` — plans
  must not fabricate gold-set ground truth. (Resolves the STATE.md "gold-set construction methodology"
  flag.)
- **D-10: Gold-set case mix must include all four:** conformant, non-conformant, **insufficient-evidence
  (abstention)**, and **false-conformance traps** ("looks conformant but isn't"). The gate must exercise
  the failure modes this phase exists to control, not just the happy path.
- **D-11: Gate bar = zero hallucinated citations (hard fail) + capped false-conformance + over-abstention
  tracking.** Any fabricated citation fails the gate outright. False-conformance rate must be ≤ a small
  cap, and over-abstention is tracked so the agent can't game the gate by always abstaining. *The exact
  false-conformance cap % is set at planning time (depends on final gold-set size); propose a default for
  Rick to confirm.*
- **D-12: The eval harness is a RELEASE GATE that runs on the Ubuntu server against the real Qwen3
  30B-A3B and blocks Phase 5.** Passing it is the precondition for scaling to other domains. Mac-side CI
  runs only mocked/unit tests. The gate result (pass/fail + metrics) is recorded in the run manifest.

### Slice Scope & Mini-Report (ASMT-04)
- **D-13: Agent inputs = assessor-confirmed TopologyDraft + FirewallRuleIR + normalized asset inventory**
  (all Phase 2 outputs). The agent reasons over zone/conduit structure, whether the firewall actually
  enforces each conduit boundary, and what assets live in each zone. The agent reads only the normalized
  evidence model — never raw files (Phase 2 invariant).
- **D-14: 62443-3-2 scope = zone/conduit identification + target-SL assignment/check + conduit-boundary
  conformance** against retrieved -3-2 requirements. Full quantitative ZCR risk-assessment steps are
  deferred to keep the slice thin. (ASMT-04)
- **D-15: Define a minimal SEED `Finding` + run-manifest persistence schema in this phase, coordinated
  with Phase 3.** Phase 3 (the Traceability Data Model) is **not yet built**, and project research is
  emphatic that traceability cannot be cleanly retrofitted. Pragmatic resolution: this slice defines the
  thinnest record it needs (evidence refs, cited clause ID + version, verdict, 3-level confidence +
  justification, adjudication-state field, model/quant/corpus-version/prompt-hash manifest fields),
  **explicitly designed as the seed Phase 3 will generalize/migrate.** Accept that Phase 3 formalizes it.
  *(See Deferred Ideas — building Phase 3 first was offered and declined in favor of unblocking Phase 4.)*
- **D-16: Mini-report = structured findings → deterministic Markdown render + per-zone conformance roll-up
  STUB.** Findings persist as structured records (forward-compatible with Phase 3/6/7). The per-zone
  conformance roll-up is a **stub**, not the real Phase 6 scoring engine. Adjudication-state fields are
  present in the data model, but the adjudication UI and narrative report are deferred to Phases 7/9.
  No HTML/web UI now.
- **D-17: Retrieval corpus = Phase 1 authored rubric + public CSF 2.0 (zero-verbatim).** Index the
  always-shippable authored/paraphrased 62443 rubric + the public CSF 2.0 catalog as the retrieval
  corpus; findings cite the authored clause IDs. Build a **clean ingestion seam** for the assessor's BYO
  licensed *verbatim* 62443 copy (local-only, never shipped) but **defer actually indexing verbatim
  text** to keep this slice simple and the copyright posture clean. (RAG-01/RAG-02; honors Phase 1's
  zero-verbatim deferral.)

### Claude's Discretion
- Vector store concrete wiring (LanceDB per `CLAUDE.md` stack), index/collection layout, and whether the
  standards-corpus index is physically separate from the Phase 2 evidence index (it should be — different
  lifecycle, different corpus).
- Reranking is **always-on** (bge-reranker-v2-m3 per research) — model/threshold tuning is discretion.
- Clause-aware chunking: reuse / adapt the Phase 2 clause-aware chunking + clause-ID metadata approach
  for the standards corpus rather than inventing a new chunker.
- Retrieval `k`, the relevance-floor threshold (D-05), and the citation normalized-overlap threshold
  (D-06) — pick sane defaults, then tune against the gold set.
- Closed-context prompt construction / system-prompt design that enforces "ground only in retrieved
  text" and the abstention contract.
- Per-engagement vector namespacing — follow the Phase 2 / Phase 3 engagement-isolation pattern; do not
  invent a parallel isolation mechanism.
- The exact pytest structure for the eval harness and the mocked-LLM unit-test seams.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope & requirements
- `.planning/ROADMAP.md` §"Phase 4: Zones & Conduits Vertical Slice (RAG + Grounded Agent + Eval Gate)" — goal, 5 success criteria, requirement IDs, `Mode: mvp`, `Depends on: Phase 1, 2, 3`
- `.planning/REQUIREMENTS.md` §"Retrieval & Grounding (RAG)" — RAG-01..04 full text
- `.planning/REQUIREMENTS.md` §"Assessment Agents (ASMT)" — ASMT-04, ASMT-06 full text
- `.planning/REQUIREMENTS.md` §"Defensibility & Human-in-the-Loop (QUAL)" — QUAL-04 (eval-harness release gate) full text

### Architecture & design (project research)
- `.planning/research/SUMMARY.md` §"Phase 4: One Domain Analyst End-to-End" — the canonical Phase 4 plan-of-record (delivers/uses/pitfalls/flags); §"Recommended Stack › Orchestration debate" — Pydantic-AI vs LangGraph resolution (drives D-01)
- `.planning/research/ARCHITECTURE.md` — components 2 (evidence pipeline → LanceDB + reranker), 4 (domain analyst agent contract `analyze(corpus_slice, catalog_slice) -> list[Finding]`), 5 (deterministic orchestrator), 6 (scoring is deterministic, not LLM)
- `.planning/research/PITFALLS.md` §"Pitfall 1" (62443 copyright — drives D-17), §"Pitfall 2" (fabricated citations/abstention — drives D-05/06/08/11), §"Pitfall 3" (clause-aware chunking), §"Pitfall 5" (multi-agent drift / structured-output failure → constrained decoding + quarantine, drives D-06), §"Pitfall 9" (traceability can't be retrofitted — drives D-15)

### Stack & hardware
- `CLAUDE.md` §"Technology Stack" — Ollama, Pydantic-AI 1.106.x, LanceDB, bge-m3, bge-reranker-v2-m3, SQLModel; OpenAIChatModel + OpenAIProvider(base_url) Ollama pattern; §"Hardware Guidance" — the 12–16 GB GPU marginal-tier row (drives D-02/D-04); §"Model Notes" — Command R citation grounding (optional A/B for the citation agent)

### Upstream contracts (consumed by this phase)
- `.planning/phases/01-standards-as-data-crosswalk-foundation/01-CONTEXT.md` — catalog/crosswalk decisions; D-03 (requirement-level records w/ clause IDs, SL applicability), zero-verbatim posture (drives D-17), and the deferred "BYO licensed-copy ingestion → Phase 4 RAG" note
- `ohm_ai/standards/catalog.py`, `ohm_ai/standards/models.py`, `ohm_ai/standards/crosswalk.py` — the catalog query API + record shape the agent grounds against and cites
- `ohm_ai/evidence/model.py`, `ohm_ai/evidence/store.py`, `ohm_ai/evidence/isolation.py` — normalized `EvidenceItem` model + per-engagement SQLite store + engagement isolation (the agent's input substrate, D-13)
- `ohm_ai/evidence/topology_gate.py` + `ohm_ai/evidence/parsers/diagram.py` — confirmed TopologyDraft contract (zones/conduits structure input, D-13)
- `ohm_ai/evidence/parsers/firewall/ir.py` — `FirewallRuleIR` (conduit-boundary enforcement input, D-13)
- `pyproject.toml` — current pinned deterministic-core deps + the `[docs]`/`[ocr]` optional-extras pattern and the Python-3.14/Intel-Mac torch-wheel constraint (drives D-03; Phase 4 adds the ML deps in a Linux-targeted group)

### External (one-time offline; verify at build time — NOT runtime deps)
- Qwen3 30B-A3B Ollama model tag — confirm exact tag + quant + offload behavior on the reference box (D-04)
- bge-m3 + bge-reranker-v2-m3 weights — pre-cache on the Ubuntu server for offline use

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`ohm_ai/standards/` (Phase 1, built):** catalog query API, requirement records with stable clause
  IDs + SL applicability, deterministic crosswalk resolver, CSF allow-list. This is the grounding/
  citation target — the agent retrieves rubric text and cites these clause IDs (D-06, D-17).
- **`ohm_ai/evidence/` (Phase 2, built):** normalized `EvidenceItem` model, per-engagement SQLite store,
  engagement isolation, parser registry, `FirewallRuleIR`, confirmed `TopologyDraft` gate, asset
  inventory normalization. The agent's input substrate (D-13) — reuse the isolation + store patterns.
- **Phase 2 clause-aware chunking + clause-ID metadata** approach should be reused/adapted for indexing
  the standards corpus rather than writing a new chunker.
- **pytest + pytest-asyncio + mock-the-LLM convention** (pyproject `asyncio_mode = "auto"`) — the seam
  for Mac-side unit tests under D-03.

### Established Patterns
- **Deterministic / non-deterministic split is the project's central invariant:** crosswalk + scoring are
  code, never LLM (the agent never does the crosswalk math). This phase adds the *first* LLM layer and
  must keep verification (citation check, scoring stub) deterministic.
- **"Fail loud, never partial-parse / never silent-drop"** (Phase 2) generalizes here to "quarantine, not
  drop" on citation near-miss (D-06) and "abstain, don't fabricate" (D-05).
- **Optional-extras dependency grouping** (`[docs]`, `[ocr]`) for platform-constrained heavy deps — the
  Phase 4 ML stack (pydantic-ai, lancedb, sentence-transformers, ollama client) follows the same pattern,
  Linux-targeted (D-03).

### Integration Points
- The agent consumes Phase 1 catalog (grounding) + Phase 2 evidence (input) and produces the **first
  `Finding` records** in the system. Because **Phase 3 is not yet built**, the seed `Finding` + manifest
  schema defined here (D-15) is the de-facto first traceability contract — design it to be the seed Phase
  3 generalizes, not a throwaway.
- The eval gate (D-12) is a new cross-phase control surface: passing it gates Phase 5.

</code_context>

<specifics>
## Specific Ideas

- Domain-agent contract should follow the research's uniform shape: `analyze(corpus_slice,
  catalog_slice) -> list[Finding]`, structured output via Pydantic-AI + Ollama grammar-constrained
  decoding.
- Optionally A/B Command R 35B for the citation step specifically (built-in inline citation grounding,
  per `CLAUDE.md` Model Notes) — but Qwen3 30B-A3B remains the primary reasoner (D-04).
- Gold-set cases build directly on existing Phase 2 evidence fixtures (D-09) — reuse, don't re-fabricate.
- Run manifest fields (model, quantization, corpus version, prompt-template hash) are recorded per run
  and carry the eval-gate result (D-12) — this is the seed of Phase 3's reproducibility manifest.

</specifics>

<deferred>
## Deferred Ideas

- **Build Phase 3 (Traceability Data Model) first.** Offered as the clean-contract option for D-15 and
  declined in favor of unblocking Phase 4 now; the seed schema defined here is designed for Phase 3 to
  generalize. If the seed schema proves painful, revisit reordering.
- **Indexing the assessor's BYO verbatim licensed 62443 copy** — only the ingestion *seam* is built this
  phase (D-17); actually indexing verbatim text is deferred (higher-fidelity grounding, but more work +
  local-only/zero-ship enforcement).
- **Full quantitative 62443-3-2 risk-assessment ZCR steps** — deferred from D-14; this slice does
  zone/conduit ID + target SL + boundary conformance only.
- **Real deterministic scoring engine + cross-framework projection** — Phase 6 (this phase ships a stub,
  D-16).
- **Human-in-the-loop adjudication UI + narrative report-writer + remediation roadmap** — Phase 7
  (adjudication-state fields exist in the data model now, D-16; the UI does not).
- **LangGraph workflow graph / durable checkpoints / resumability** — Phase 8 (clean seam left, D-01).
- **Other assessment domains + remaining frameworks (62443-3-3, -2-1, full CSF)** — Phase 5, gated by
  this phase's eval harness passing (D-12).

</deferred>

---

*Phase: 4-Zones & Conduits Vertical Slice (RAG + Grounded Agent + Eval Gate)*
*Context gathered: 2026-06-05*
