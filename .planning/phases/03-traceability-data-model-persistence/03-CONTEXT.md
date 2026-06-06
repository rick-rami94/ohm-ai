# Phase 3: Traceability Data Model + Persistence - Context

**Gathered:** 2026-06-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the **shared persistence contract** every later component reads/writes: the SQLite
data model linking **finding → evidence span → control ID+version → score → run manifest**,
plus the **per-engagement isolation boundary** that both relational AND vector data live
inside. Designed **before any findings exist** — getting the record shapes right now is
load-bearing because no consumer exists yet to battle-test them.

**In scope (SCOR-03, QUAL-03):**
- The **Finding** record: one finding ↔ one control, carrying its evidence `SourceSpan`,
  cited clause ID+framework+edition, a reference to its run manifest + producing agent, an
  adjudication-state seam, and a timestamp.
- The **RunManifest** record (+ per-agent model entries): full reproducibility set pinned
  per assessment run (QUAL-03).
- The **Score** persistence shape: stored score records + an explicit `score_contribution`
  link table enabling SCOR-03 drill-down (score → contributing findings → cited evidence).
- The **per-engagement isolation contract** extended to vector data: an
  `engagements/<eid>/vectors/` layout mirroring the existing `evidence.sqlite` pattern; the
  shared, versioned standards corpus index lives outside engagement dirs.

**Out of scope (later phases):**
- Scoring **engine/algorithm** (Phase 6) — Phase 3 only defines the score *persistence shape*
  and drill-down links, not how scores are computed.
- The **adjudication flow/UI** (Phase 7) — Phase 3 ships only the adjudication *fields* (the seam).
- **RAG indexing / retrieval / embedding** (Phase 4) — Phase 3 defines the per-engagement
  vector *isolation contract + layout*, not the actual indexing or query path.
- The domain **agents** that emit findings (Phases 4–5).

**Mode:** mvp (vertical-slice planning per ROADMAP `**Mode:** mvp`).

</domain>

<decisions>
## Implementation Decisions

### Finding Record Shape
- **D-01:** **One finding ↔ one control (atomic traceable unit).** A finding asserts that one
  evidence span supports/contradicts exactly one control at one SL. Evidence relevant to three
  controls becomes three finding rows. Mirrors the one-row-per-edge crosswalk shape (Phase 1
  D-11); gives the cleanest SCOR-03 drill-down and the simplest per-control scoring rollup;
  avoids the "accept for control A, reject for B" ambiguity that a multi-control finding would
  create against the adjudication seam (D-02).
- **D-02:** **Adjudication seam ships now (QUAL-01 / QUAL-02 forward-compat).** The Finding model
  includes adjudication fields in Phase 3 even though the adjudication *flow* is Phase 7:
  an `adjudication_status` (proposed / accepted / edited / rejected), an edited-value slot, and an
  `adjudicated_at` timestamp. Mirrors how `EvidenceItem` already carries `ReviewStatus`
  (`ohm_ai/evidence/model.py`). Non-retrofittable (RESEARCH Pitfall 5); QUAL-02 ("only adjudicated
  findings feed scoring") must be expressible from the keystone table's first version — no later
  migration of the highest-traffic table.
- **D-03:** **The finding cites the standards catalog by (control_id, framework, edition).** The
  "cited clause ID+version" is the tuple already defined on `Requirement` in
  `ohm_ai/standards/models.py` (`control_id` + `framework` + `edition`, e.g. `SR 1.1` /
  `62443-3-3` / `62443-3-3:2013`). The finding stores the edition explicitly so a finding remains
  interpretable against a specific catalog version.
- **D-04:** **The evidence span is the existing `SourceSpan`.** A finding anchors to evidence via
  the `SourceSpan` citation anchor in `ohm_ai/evidence/model.py` (source_file_id + page/row/line/
  char) and the evidence row id, referenced by `(id, engagement_id)` per `store.py`'s documented
  forward-contract. No new evidence-side schema.

### Run Manifest (Reproducibility)
- **D-05:** **Run-level manifest + per-agent model entries.** One `RunManifest` per assessment run
  holds run-wide config; a per-agent sub-record captures `model` + `quantization` +
  `prompt_template_hash` for each domain agent (the design is multi-agent by domain and agents may
  run different models/quant levels). Each finding references its `run_manifest_id` AND the
  agent-entry that produced it — honoring multi-agent reality without denormalizing full config onto
  every finding.
- **D-06:** **Full reproducibility set pinned per run.** The manifest pins: model, quantization,
  **corpus version**, **catalog version** (Phase 1 D-09), **crosswalk version** (Phase 1 D-09),
  **embedding model**, **reranker model**, **prompt-template hash(es)**, and timestamp. Rationale:
  retrieval (embedding + reranker) decides which evidence surfaces → which findings exist; catalog/
  crosswalk versions decide mapping. Two runs with identical manifests must be genuinely
  reproducible — the minimal (model/quant/corpus) set would miss crosswalk edits and embedding swaps.

### Score Persistence & Drill-Down
- **D-07:** **Persist scores as records + explicit finding links (materialized traceability).** A
  score row references its `run_manifest_id` and links to contributing findings via a
  `score_contribution` table (`score_id → finding_id`). Snapshots inputs so a score stays
  reproducible and decomposable even after findings are re-adjudicated; Phase 7 reports get stable
  numbers. Chosen over compute-on-read (which would have no historical snapshot and would let a later
  re-adjudication silently change past report figures).
- **D-08:** **Atomic score grain = per (framework, control); rollups derived downward.** Store one
  score per control (the level findings attach to), then derive/materialize rollups (per CSF
  function, per 62443 part, per assessment domain, overall) that link back down to the atomic
  per-control scores. Drill-down is following links downward. Gives SCOR-04 (per-control SL
  conformance) a natural home. NOTE: the scoring *algorithm* is Phase 6 — Phase 3 only fixes the
  table grain + link structure that makes drill-down possible.

### Per-Engagement Isolation (Vector + Relational)
- **D-09:** **Per-engagement vector directory — structural isolation.** Client evidence vectors live
  at `engagements/<eid>/vectors/` (LanceDB), mirroring the existing per-engagement `evidence.sqlite`
  in `ohm_ai/evidence/isolation.py`. Cross-engagement leak is *physically impossible* because the
  data isn't in a shared store — the same posture `store.py` gives SQLite (no all-engagements read
  path). Chosen over a shared store + `engagement_id` filter, which reintroduces the
  "forget-the-filter" cross-read risk the relational layer was deliberately designed to eliminate.
  (Phase 3 defines the layout/contract; actual indexing is Phase 4.)
- **D-10:** **Standards corpus = single shared, versioned index outside engagement dirs.** The
  standards corpus (authored rubric text for RAG) is shared reference data with **zero client data**
  (like the Phase 1 catalog), so it is one shared, versioned vector index living outside the
  per-engagement folders. The manifest's `corpus version` (D-06) pins which corpus build a run used.
  Cleanly separates shared-reference-data from per-client-data; no per-engagement duplication.

### Claude's Discretion
- **Schema migration approach:** follow the existing `SQLModel.metadata.create_all` + JSON-envelope
  pattern (`ohm_ai/evidence/store.py`); no Alembic for v1 (single-user local tool). New finding/
  score/manifest tables are ADDED to the per-engagement `evidence.sqlite` alongside `evidence_item`,
  referencing evidence rows by `(id, engagement_id)` — per store.py's documented forward-contract.
- **Exact table/column layout, table names, index choices, and FK vs JSON-column trade-offs** —
  subject to the cardinality/link decisions above. May reuse the "thin scalar columns + `*_json`
  envelope" pattern where a record has a rich validated payload, or normalize where columns are
  queried/joined (e.g. `score_contribution`).
- **Nullable Phase-7 seams on Finding** (e.g. severity / risk-rating / rationale slots) — add as
  forward-compatible nullable fields at discretion, the same way Phase 1 added `verbatim_source_ref`.
- **Engagement-level record / `manifest.json` ownership & contents** — `isolation.py` notes
  `manifest.json` is "created by later slices"; Phase 3 may formalize the engagement record at
  discretion (kept minimal — engagement id, created-at, status).
- **Module layout** — likely a new `ohm_ai/traceability/` (or similar) package for the finding/
  score/manifest models + store, following the `standards/` and `evidence/` conventions.
- **Whether to materialize rollup scores vs compute them** — D-07/D-08 fix the atomic shape; rollup
  materialization strategy is an implementation choice.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope & requirements
- `.planning/ROADMAP.md` §"Phase 3: Traceability Data Model + Persistence" — goal, 4 success
  criteria, requirement IDs (SCOR-03, QUAL-03), `Depends on: Phase 1, Phase 2`, `Mode: mvp`
- `.planning/REQUIREMENTS.md` §"Scoring & Conformance (SCOR)" — SCOR-03 (full traceability:
  score → evidence + control + run manifest)
- `.planning/REQUIREMENTS.md` §"Defensibility & Human-in-the-Loop (QUAL)" — QUAL-03 (run manifest:
  model, quantization, corpus version), plus QUAL-01/QUAL-02 (adjudication seam rationale, D-02)

### Existing code this phase extends (load-bearing — read before designing schema)
- `ohm_ai/evidence/model.py` — `SourceSpan` (the citation anchor, D-04), `Provenance`,
  `ReviewStatus` (the adjudication-seam precedent, D-02), `EvidenceItem` keystone model
- `ohm_ai/evidence/store.py` — the per-engagement `EvidenceStore`, the thin-envelope-row pattern,
  and the DOCUMENTED forward-contract: "Phase 3 can ADD finding/score/manifest tables alongside it
  WITHOUT migrating these evidence rows … reference an evidence row by `id` + `engagement_id`"
- `ohm_ai/evidence/isolation.py` — the `engagements/<eid>/` per-engagement directory layout +
  sha256-addressed blobs; the structural-isolation pattern D-09 mirrors for vectors
- `ohm_ai/standards/models.py` — `Requirement` (`control_id` + `framework` + `edition` = the cited
  clause ID+version, D-03); `DatasetVersion` precedent for catalog/crosswalk versioning (D-06)

### Prior-phase decisions carried forward
- `.planning/phases/01-standards-as-data-crosswalk-foundation/01-CONTEXT.md` — D-09 (per-record
  edition + dataset-level version feeding the run manifest), D-03 (requirement-level records)

### Architecture & pitfalls (project research)
- `.planning/research/PITFALLS.md` §"Pitfall 5" (non-retrofittable provenance — drives D-02, D-04),
  §"Pitfall 9" (non-reproducible/untraceable assessments — drives D-05, D-06, D-07)
- `.planning/research/ARCHITECTURE.md` — overall data-flow / persistence architecture
- `CLAUDE.md` §"Technology Stack" — Pydantic v2 + SQLite (SQLModel); **LanceDB** as the embedded
  vector store (D-09/D-10); uv, ruff, pytest; strictly-local constraint

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ohm_ai/evidence/store.py::EvidenceStore` + `EvidenceRow` — the per-engagement SQLModel store
  pattern (thin scalar columns + `item_json` envelope) to replicate for Finding/Score/Manifest tables.
- `ohm_ai/evidence/isolation.py::engagement_dir / engagement_db_path` — reuse directly; extend with a
  `vectors/` subdir helper for D-09.
- `ohm_ai/evidence/model.py::SourceSpan` — the evidence-span citation anchor a Finding references (D-04).
- `ohm_ai/standards/models.py::Requirement` — the `(control_id, framework, edition)` cited-clause tuple (D-03).

### Established Patterns
- **Per-engagement SQLite + mandatory indexed `engagement_id` on every row; no cross-engagement read
  method** (EVID-01 enforcement in `store.py`). Finding/Score/Manifest tables MUST follow this.
- **One SQLModel class = Pydantic schema AND SQLite table** (`standards/models.py`).
- **`StrEnum` for status/relationship enums** (ruff UP042 rule) — use for `adjudication_status`.
- **`create_all` (no migrations); JSON columns for rich payloads, scalar columns for indexed queries.**

### Integration Points
- Phase 4 RAG indexes into the `engagements/<eid>/vectors/` layout (D-09) and the shared standards
  corpus index (D-10) that THIS phase defines.
- Phase 4–5 domain agents WRITE Finding rows against this model; Phase 6 scoring READS adjudicated
  findings and WRITES Score + `score_contribution` rows; Phase 7 report/adjudication READS the full
  traceability chain and fills the adjudication seam (D-02).
- The RunManifest (D-05/D-06) is the reproducibility record every assessment-run output attaches to.

</code_context>

<specifics>
## Specific Ideas

- Finding traceability chain to realize end-to-end: `Finding(SourceSpan + evidence_row_id) →
  (control_id, framework, edition) → Score(score_contribution) → RunManifest(+ per-agent entry)`.
- Run manifest as a small header record + a `run_agent_entry` child table (per-agent model/quant/
  template-hash), so a finding stores `(run_manifest_id, agent_entry_id)` rather than full config.
- `score_contribution` as a normalized link table (`score_id`, `finding_id`) — the explicit
  drill-down join for SCOR-03.
- Per-engagement vector helper mirroring `engagement_db_path`: e.g. `engagement_vectors_dir(root, eid)
  -> engagements/<eid>/vectors/`.
- Stamp the same dataset-version discipline as Phase 1 (D-09) into the manifest's catalog/crosswalk
  version fields so reproducibility is provable across reference-data changes.

</specifics>

<deferred>
## Deferred Ideas

- **Adjudication audit-trail / edit history** (full who-changed-what-when log on findings) —
  considered; the Phase 3 seam (D-02) stores current state + `adjudicated_at`, not a full history.
  Revisit in Phase 7 if defensibility requires a complete adjudication audit log.
- **Engagement-level `manifest.json` rich metadata** (client name, scope notes, engagement
  lifecycle states) — `isolation.py` reserves `manifest.json` for "later slices"; kept minimal in
  Phase 3 (Claude's discretion). Expand when the UI (Phase 9) needs engagement management.
- **Scoring algorithm / weighting / conformance math** — Phase 6 owns this; Phase 3 fixes only the
  persistence shape (D-07, D-08).
- **Severity / risk-rating fields on findings** — may be added now as nullable seams (Claude's
  discretion), but the rating *logic* and exec-summary roll-up belong to Phase 7.

</deferred>

---

*Phase: 3-Traceability Data Model + Persistence*
*Context gathered: 2026-06-06*
