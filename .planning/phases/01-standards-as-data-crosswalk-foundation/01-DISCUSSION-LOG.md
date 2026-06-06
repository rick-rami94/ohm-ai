# Phase 1: Standards-as-Data + Crosswalk Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-05
**Phase:** 1-Standards-as-Data + Crosswalk Foundation
**Areas discussed:** Rubric authoring scope, Crosswalk sourcing & curation, Catalog format & versioning, Crosswalk semantics & shape

---

## Rubric Authoring Scope

### Breadth in Phase 1

| Option | Description | Selected |
|--------|-------------|----------|
| Thin slice, all four | Schema + representative set per framework, full CSF 2.0; spine end-to-end; bulk authoring deferred (Walking-Skeleton) | |
| Full -3-3 + CSF 2.0 now | Complete -3-3 rubric + full CSF 2.0; scaffold -3-2/-2-1 | |
| All four fully authored | Complete paraphrased rubric for -3-3, -3-2, -2-1 + full CSF 2.0 | ✓ |

**User's choice:** All four fully authored.
**Notes:** Rick is the domain expert and wants the complete catalog in place before consuming agents exist. Thinking-partner flag raised: front-loading the rubric before any agent consumes it means record *structure* won't be battle-tested until later — so getting the record shape right now is the priority.

### Authoring workflow

| Option | Description | Selected |
|--------|-------------|----------|
| Tool scaffolds IDs, I author text | Tool generates ID/structure skeleton; Rick fills paraphrased rubric prose | ✓ |
| I supply text, tool structures it | Rick supplies content; tool normalizes into schema | |
| Tool drafts from public sources | Tool drafts paraphrase from non-ISA public sources to edit (legal caution) | |

**User's choice:** Tool scaffolds IDs, I author text.
**Notes:** Cleanest legal posture — factual skeleton automated, copyrightable paraphrase human-authored; no AI-derived works from 62443 IP.

### Record granularity

| Option | Description | Selected |
|--------|-------------|----------|
| Requirement-level + rich metadata | One record per requirement; clause ID, framework/part/edition, cross-refs, SL/function·category/maturity | ✓ |
| Requirement-level, minimal metadata | ID + rubric + framework/version only; richer metadata later | |
| Coarser: one record per clause group | Group sub-requirements under parent clause; loses per-RE citation precision | |

**User's choice:** Requirement-level + rich metadata.
**Notes:** Aligns with Pitfall 3 (structure-aware, clause-ID citation) and Pitfall 4 (ID validation).

---

## Crosswalk Sourcing & Curation

### Seed sources + CSF version bridge

| Option | Description | Selected |
|--------|-------------|----------|
| OLIR + ISAGCA, bridge, hand-fill | Seed -3-3→CSF from OLIR; bridge 1.1→2.0; cross-check ISAGCA; hand-curate -3-2/-2-1 gaps | ✓ |
| ISAGCA primary, OLIR cross-check | Lead with ISAGCA (if already 2.0); validate with OLIR | |
| Author crosswalk from my expertise | Map everything by hand; OLIR/ISAGCA as references only | |

**User's choice:** OLIR + ISAGCA, bridge, hand-fill.

### Bridge lineage provenance

| Option | Description | Selected |
|--------|-------------|----------|
| Full lineage, bridged rows flagged | Source, original version, direct-vs-bridged, final csf_version=2.0 | ✓ |
| Final mapping + source only | Resolved 2.0 mapping + source; no bridge detail | |

**User's choice:** Full lineage, bridged rows flagged.

### 62443 control-ID skeleton provenance

| Option | Description | Selected |
|--------|-------------|----------|
| I provide/confirm the ID skeleton | Rick supplies authoritative 62443 ID lists (holds licensed copy); tool scaffolds | ✓ |
| Tool derives from public structure, I verify | Executor assembles factual ID list from public structure; Rick verifies | |

**User's choice:** I provide/confirm the ID skeleton.

---

## Catalog Format & Versioning

### Source of truth + query surface

| Option | Description | Selected |
|--------|-------------|----------|
| Versioned JSON files, in-memory query | JSON source of truth; typed query API in memory; SQLite deferred to Phase 3 | |
| Versioned JSON files, seed SQLite now | JSON source of truth; Phase 1 also stands up SQLite | |
| SQLite is source of truth | DB-first; edit via tooling; export snapshots | ✓ |

**User's choice:** SQLite is source of truth.
**Notes:** Thinking-partner tension raised — binary .db isn't diffable/hand-editable, which conflicts with hand-authored rubric + full provenance + versioning. Resolved by follow-up below.

### Authoring path under SQLite-as-truth (follow-up)

| Option | Description | Selected |
|--------|-------------|----------|
| Git-tracked seed files → build SQLite | Hand-author git-tracked seed files; deterministic build materializes SQLite query layer | ✓ |
| Edit DB via tooling + commit dump | Author in DB via CLI; export SQL/JSON dump for git history | |
| Python/SQL seed scripts are the source | Write seed scripts that build the DB; scripts are the editable artifact | |

**User's choice:** Git-tracked seed files → build SQLite.
**Notes:** Reconciles SQLite-as-query-truth with git-auditable, hand-curated reference data. Seed files = diffable provenance; SQLite rebuildable from seeds.

### Meaning of "versioned"

| Option | Description | Selected |
|--------|-------------|----------|
| Per-record edition + dataset version | Edition/version per record + bumpable catalog/crosswalk dataset version | ✓ |
| Per-record edition only | Edition on each record; no dataset-level version | |
| Dataset version only | Single catalog/crosswalk version; editions implied | |

**User's choice:** Per-record edition + dataset version.

### CSF 2.0 ID allow-list enforcement

| Option | Description | Selected |
|--------|-------------|----------|
| Load-time validation + test gate | Loader fails loudly on stray/1.1 ID; pytest asserts zero invalid + GOVERN present | ✓ |
| Test gate only | pytest validates; no runtime guard | |
| Runtime validation only | Validate on load; no regression test | |

**User's choice:** Load-time validation + test gate.

---

## Crosswalk Semantics & Shape

### Cardinality & directionality

| Option | Description | Selected |
|--------|-------------|----------|
| Many-to-many, bidirectional | Each mapping its own edge; resolver answers both directions | ✓ |
| 62443→CSF only, invert for reverse | Author one direction; invert at query time | |
| One-to-one primary | Single best counterpart per control | |

**User's choice:** Many-to-many, bidirectional.

### Mapping states

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit states: mapped / none / unmapped | Distinguish deliberate no-equivalent from not-yet-curated | |
| Row present = mapped, absent = unknown | Two-state; absence is ambiguous | ✓ |

**User's choice:** Row present = mapped, absent = unknown.
**Notes:** Acknowledged trade-off — can't formally prove coverage / distinguish deliberate gap from backlog. Accepted for Phase 1; typed rationale on edges partially compensates.

### Edge detail

| Option | Description | Selected |
|--------|-------------|----------|
| Typed relationship + rationale | equivalent/partial/related + authored rationale per edge, with provenance | ✓ |
| Mapping + provenance only | Edge + source/version/lineage; no relationship qualifier | |

**User's choice:** Typed relationship + rationale.

---

## Claude's Discretion

- Concrete seed-file format (JSON vs CSV vs YAML).
- SQLite schema/table layout, query-API signatures, deterministic build-step structure.
- Module layout (may follow architecture research's `standards/` sketch, adapted to seed→SQLite build).
- pytest structure for ID allow-list + resolver determinism tests.
- Optional forward-compatible record slot for "verbatim source = user's licensed copy."

## Deferred Ideas

- Bring-your-own licensed-62443-copy ingestion/retrieval wiring → Phase 4 (RAG).
- Three-state mapping + formal coverage report → revisit when scoring/reporting needs it.
- Full data-model + persistence layer → Phase 3.
