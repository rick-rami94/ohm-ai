# Phase 3: Traceability Data Model + Persistence - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-06
**Phase:** 03-traceability-data-model-persistence
**Areas discussed:** Finding shape + adjudication seam, Run manifest scope + contents, Score persistence + drill-down, Per-engagement vector isolation

---

## Finding shape + adjudication seam

### Finding↔control cardinality

| Option | Description | Selected |
|--------|-------------|----------|
| One finding → one control | Atomic unit: one evidence span ↔ one control at one SL; N controls = N rows. Cleanest SCOR-03 drill-down, mirrors one-row-per-edge crosswalk (D-11). | ✓ |
| One finding → many controls | Finding carries a list of control_ids. Fewer rows, but drill-down/scoring need unnest and per-control adjudication gets ambiguous. | |

**User's choice:** One finding → one control (D-01)

### Adjudication seam now?

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — include the seam now | adjudication_status + edited-value + adjudicated-at in Phase 3, like EvidenceItem.ReviewStatus. Non-retrofittable (Pitfall 5); QUAL-02 needs it. | ✓ |
| No — findings only, adjudication later | Smaller Phase 3 schema, but a keystone-table migration in Phase 7. | |

**User's choice:** Yes — include the seam now (D-02)
**Notes:** Mirrors the existing EvidenceItem.ReviewStatus precedent and the Phase 1 verbatim_source_ref seam pattern.

---

## Run manifest scope + contents

### Manifest scope

| Option | Description | Selected |
|--------|-------------|----------|
| Run manifest + per-agent model entries | Run-level header + per-domain-agent model/quant/template-hash; finding refs manifest + agent entry. | ✓ |
| Single model per run (flat) | One model for the whole run. Simplest, but can't represent per-agent model differences. | |
| Per-finding model copy | Each finding carries its own model config inline. Max granularity, heavy duplication. | |

**User's choice:** Run manifest + per-agent model entries (D-05)

### Manifest fields

| Option | Description | Selected |
|--------|-------------|----------|
| Full reproducibility set | model, quant, corpus/catalog/crosswalk versions, embedding, reranker, prompt-template hash, timestamp. | ✓ |
| QUAL-03 minimum only | model, quant, corpus version, timestamp. Smaller, but misses crosswalk/embedding changes. | |

**User's choice:** Full reproducibility set (D-06)

---

## Score persistence + drill-down

### Score storage

| Option | Description | Selected |
|--------|-------------|----------|
| Persist scores + explicit finding links | Score row + run_manifest_id + score_contribution(score_id→finding_id). Snapshots inputs, stable reports. | ✓ |
| Compute on-read (view) | No score table; derive from adjudicated findings on demand. Always live, but no snapshot; re-adjudication mutates past numbers. | |

**User's choice:** Persist scores + explicit finding links (D-07)

### Score grain

| Option | Description | Selected |
|--------|-------------|----------|
| Per (framework, control) atomic, rollups derived | Store per-control scores (where findings attach); derive function/part/domain/overall rollups linking down. | ✓ |
| Per-domain / per-framework only | Coarser; drill-down needs reconstruction, SCOR-04 SL conformance homeless. | |

**User's choice:** Per (framework, control) atomic, rollups derived (D-08)
**Notes:** Scoring algorithm itself is Phase 6 — only the persistence shape is decided here.

---

## Per-engagement vector isolation

### Vector layout

| Option | Description | Selected |
|--------|-------------|----------|
| Per-engagement directory | engagements/<eid>/vectors/ (LanceDB), mirroring evidence.sqlite. Structural isolation. | ✓ |
| Shared store + engagement_id partition | One store filtered per query. Fewer files, but reintroduces forget-the-filter cross-read risk. | |

**User's choice:** Per-engagement directory (D-09)

### Standards corpus

| Option | Description | Selected |
|--------|-------------|----------|
| Single shared versioned index | Corpus outside engagement dirs (zero client data); manifest "corpus version" pins the build. | ✓ |
| Per-engagement corpus copy | Each engagement copies the corpus. Self-contained but duplicative; muddies corpus version. | |

**User's choice:** Single shared versioned index (D-10)

---

## Claude's Discretion

- Schema migration approach (follow existing `create_all` + JSON-envelope; no Alembic for v1).
- Exact table/column layout, table names, index choices, FK-vs-JSON-column trade-offs.
- Nullable Phase-7 seams on Finding (severity / risk-rating / rationale slots).
- Engagement-level record / `manifest.json` ownership & contents (kept minimal).
- Module layout (likely a new `ohm_ai/traceability/` package).
- Whether to materialize rollup scores vs compute them.

## Deferred Ideas

- Adjudication audit-trail / full edit history on findings — Phase 7 if defensibility requires it.
- Engagement-level `manifest.json` rich metadata (client name, scope, lifecycle) — Phase 9 / UI.
- Scoring algorithm / weighting / conformance math — Phase 6.
- Severity / risk-rating logic and exec-summary rollup — Phase 7 (nullable seams may be added now).
