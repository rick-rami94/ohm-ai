# Phase 1: Standards-as-Data + Crosswalk Foundation - Context

**Gathered:** 2026-06-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the **data spine** of Ohm AI: a versioned, queryable control catalog for all four
in-scope frameworks (IEC 62443-3-2, -3-3, -2-1, and NIST CSF 2.0) plus a **deterministic
62443↔CSF 2.0 crosswalk** that later agents map findings against. Ships **zero verbatim
62443 text**.

**In scope (STD-01..04):**
- Structured, queryable control catalog records for all four frameworks (stable IDs,
  authored rubric text, version/edition metadata)
- An authored/paraphrased 62443 requirement rubric (no verbatim text) + the full public CSF 2.0 catalog
- A versioned, deterministic 62443↔CSF 2.0 crosswalk resolved in code (never by an LLM), with per-row provenance
- Validation that every emitted CSF subcategory ID exists in the official CSF 2.0 control list

**Out of scope (later phases):**
- Evidence intake / normalization (Phase 2), data-model + persistence beyond what the catalog needs (Phase 3)
- RAG indexing and the bring-your-own-licensed-copy *ingestion/retrieval* wiring (Phase 4)
- Assessment agents, scoring, reporting (Phases 4–7)

</domain>

<decisions>
## Implementation Decisions

### Rubric Authoring Scope
- **D-01:** Author **all four frameworks fully** in Phase 1 (62443-3-3, -3-2, -2-1 rubric +
  full CSF 2.0 catalog). Largest scope, chosen deliberately — Rick is the domain expert and
  wants the complete catalog in place before the consuming agents exist.
- **D-02:** **Tool scaffolds the ID/structure skeleton; Rick authors the paraphrased rubric text.**
  The tool generates the structural skeleton (every SR/RE ID, CSF subcategory ID, -3-2
  zone/conduit requirement ID, -2-1 program-element ID) with empty rubric fields + metadata slots;
  Rick fills the paraphrased assessment-rubric prose from his own expertise. Keeps the factual
  skeleton automated and the copyrightable paraphrase human-authored — the cleanest legal posture
  (no AI-derived works from ISA/IEC 62443 IP).
- **D-03:** **Requirement-level records with rich metadata.** One record per requirement
  (SR/RE for -3-3, subcategory for CSF, program element for -2-1, zone/conduit requirement for -3-2).
  Each carries: stable clause ID, framework + part + edition/version, cross-referenced clause IDs,
  and framework-specific fields — **SL 1–4 applicability** (-3-3), **function + category** (CSF),
  **maturity level** (-2-1). Sets up clause-aware retrieval and ID validation in later phases.
- **D-04:** Phase 1 execution has genuine **human-in-the-loop authoring tasks** (Rick provides the
  62443 ID skeleton and writes rubric text). Plans must mark those tasks `autonomous: false` and
  not fabricate rubric content.

### Crosswalk Sourcing & Curation
- **D-05:** Seed the 62443↔CSF 2.0 crosswalk from **NIST OLIR** (62443-3-3→CSF reference) **+ ISAGCA**
  (free 62443↔CSF resources, cross-check). **Bridge CSF 1.1→2.0** via NIST's official 1.1→2.0
  informative-reference mapping where the OLIR source targets 1.1. **Hand-curate the -3-2 / -2-1 gaps**
  (which have little off-the-shelf CSF 2.0 mapping) from Rick's expertise.
- **D-06:** **Record full provenance lineage per row; flag bridged rows.** Each crosswalk row stores:
  `source` (OLIR / ISAGCA / assessor-authored), original target version, whether the mapping is
  direct-2.0 or **bridged-from-1.1**, and final `csf_version = 2.0`. Maximally defensible — Rick can
  show a client exactly how a mapping was derived.
- **D-07:** **Rick provides/confirms the factual 62443 control-ID skeleton** (SR/RE, zone/conduit,
  program-element ID lists) — he holds the licensed copy. CSF 2.0 IDs come from NIST's public export.
  The tool scaffolds records from those ID sets.

### Catalog Format & Versioning
- **D-08:** **Git-tracked seed files (Rick hand-authors) → deterministic build step → SQLite query layer.**
  Human-friendly, git-tracked seed files are the editable source of truth and the diffable
  provenance/version history; a deterministic build materializes the **SQLite catalog**, which is the
  single queryable runtime surface (catalog query API + crosswalk resolver read from SQLite).
  Reconciles "SQLite as source of truth" (Rick's stack pick: SQLModel/SQLite) with
  git-auditable, hand-curated reference data. SQLite is rebuildable from seeds at any time.
- **D-09:** **Versioned = per-record edition + dataset-level version.** Each record carries its
  framework edition/version (e.g. `62443-2-1 Ed 2.0:2024`, `62443-3-3:2013`, `CSF 2.0`); the catalog
  dataset and the crosswalk dataset each carry a bumpable version/semver. Both surface in queries and
  feed the later assessment run-manifest for reproducibility/provenance.
- **D-10:** **CSF 2.0 ID allow-list enforced at load-time AND via a pytest gate.** The build/loader
  validates every CSF ID (in catalog and crosswalk) against the official NIST CSF 2.0 control list and
  **fails loudly** on a stray or 1.1 ID; a pytest gate asserts zero invalid IDs and that **GOVERN is present**.
  Belt-and-suspenders against the CSF 1.1↔2.0 version-confusion pitfall (Pitfall 4 / Success Criterion 4).

### Crosswalk Semantics & Shape
- **D-11:** **Many-to-many, bidirectional.** A native 62443 ID can map to multiple CSF subcategories
  and vice versa; each mapping is its own edge/row; the deterministic resolver answers **both**
  62443→CSF and CSF→62443 (satisfies STD-04 in both directions).
- **D-12:** **Two-state mapping: row present = mapped, absent = unknown.** No separate
  "deliberate no-equivalent" vs "not yet curated" state in Phase 1. (Acknowledged trade-off: can't
  formally prove coverage / distinguish a deliberate gap from backlog — acceptable for now; the typed
  rationale on edges partially compensates.)
- **D-13:** **Typed relationship + authored rationale per edge.** Each crosswalk edge carries a
  relationship qualifier (**equivalent / partial / related**) and a short authored rationale, alongside
  `source` + `csf_version` + bridge lineage (D-06). A client sees not just *that* two controls map but
  *how closely* and *why*.

### Claude's Discretion
- Seed-file concrete format (JSON vs CSV vs YAML) — pick what makes hand-authoring long rubric prose
  and structured metadata cleanest and most diff-friendly (lean JSON or YAML for prose-bearing records;
  CSV acceptable for the crosswalk edge table if it stays readable).
- SQLite schema/table layout, query-API signatures, and the deterministic build-step structure
  (subject to the determinism/versioning decisions above).
- Module layout — may follow the architecture research's `standards/` layout
  (`catalog.py`, `crosswalk.py`, `data/`) adapted to the seed-files→SQLite build pattern.
- The exact pytest structure for the ID allow-list + crosswalk-resolver determinism tests.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope & requirements
- `.planning/ROADMAP.md` §"Phase 1: Standards-as-Data + Crosswalk Foundation" — goal, success criteria, requirement IDs (STD-01..04)
- `.planning/REQUIREMENTS.md` §"Standards & Crosswalk (STD)" — STD-01, STD-02, STD-03, STD-04 full text

### Architecture & design (project research)
- `.planning/research/ARCHITECTURE.md` §"Pattern 2: Standards-as-Data with deterministic crosswalk resolution" — the standards-as-data + deterministic-resolver pattern
- `.planning/research/ARCHITECTURE.md` §"Crosswalk Approach (quality-gate item)" — OLIR/ISAGCA sourcing, CSF 1.1→2.0 bridge, per-row provenance; the authoritative crosswalk-sourcing guidance
- `.planning/research/ARCHITECTURE.md` §"Suggested Build Order" item 1 — standards-as-data is foundational; catalog data-curation runs alongside resolver code
- `.planning/research/ARCHITECTURE.md` §"Anti-Pattern 1 / 3 / 5" — never LLM the crosswalk; never reproduce copyrighted text

### Pitfalls (load-bearing for this phase)
- `.planning/research/PITFALLS.md` §"Pitfall 2: Embedding paywalled IEC 62443 text" — zero-verbatim, bring-your-own-copy, authored-rubric posture (drives D-01, D-02, D-07)
- `.planning/research/PITFALLS.md` §"Pitfall 4: Version confusion — CSF 1.1 vs 2.0" — ID allow-list + version pinning (drives D-09, D-10)
- `.planning/research/PITFALLS.md` §"Pitfall 3: Naive chunking of clause-structured standards" — requirement-level records + clause IDs + cross-refs (drives D-03)
- `.planning/research/PITFALLS.md` §"Pitfall 9: Non-reproducible/untraceable assessments" — versioned/provenanced reference data feeds the run manifest (drives D-06, D-09)

### Stack
- `CLAUDE.md` §"Technology Stack" — Pydantic v2 + SQLite (SQLModel), uv, ruff, pytest; local-first constraints

### External data sources (one-time offline acquisition — NOT runtime deps; verify at build time)
- NIST CSF 2.0 official machine-readable export (CSF Reference Tool / bulk JSON) — canonical CSF 2.0 control list + source of CSF subcategory IDs
- NIST OLIR Informative Reference catalog, referenceId=101 — 62443-3-3 → CSF reference (verify CSF target version: 1.1 vs 2.0)
- NIST CSF 1.1→2.0 transition/informative-reference mapping — bridge source when OLIR targets 1.1
- ISAGCA (ISA Global Cybersecurity Alliance) free 62443↔CSF crosswalk resources — second authoritative source / cross-check

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None yet — greenfield project. Repo currently contains only `.planning/` and `CLAUDE.md`; no source tree exists.

### Established Patterns
- None established. This phase sets the first patterns: seed-files→SQLite build, deterministic
  crosswalk resolver, load-time + pytest validation gates.

### Integration Points
- This phase produces the catalog query API + crosswalk resolver that **every later phase consumes**
  (domain agents emit findings against catalog IDs; the resolver projects them across frameworks).
  Getting the record shape (D-03) and the resolver contract (D-11..13) right now is the load-bearing
  decision, since no consumer exists yet to battle-test it.

</code_context>

<specifics>
## Specific Ideas

- Reference the architecture research's `standards/` module sketch (`catalog.py`, `crosswalk.py`,
  `data/` with per-framework files + `crosswalk.json`) as a starting structure, adapted to the
  seed-files→SQLite build (D-08).
- Crosswalk resolver must be a pure deterministic lookup — e.g. `to_csf(control_id) -> list[Edge]`
  and `to_62443(csf_id) -> list[Edge]`, each Edge carrying relationship type + rationale + provenance.
- Stamp framework editions explicitly: `62443-3-3:2013`, `62443-3-2:2020`, `62443-2-1 Ed 2.0:2024`,
  `CSF 2.0` (Rick to confirm exact editions against his licensed copies).

</specifics>

<deferred>
## Deferred Ideas

- **Bring-your-own licensed-62443-copy ingestion/retrieval wiring** — Phase 1 satisfies STD-02 only via
  "zero verbatim text + authored rubric." The actual BYO local-copy ingestion + RAG retrieval belongs to
  the **Phase 4 RAG** work. (Optional: a record-level metadata slot pointing at "verbatim source = user's
  licensed copy" may be added now as a forward-compatible seam — Claude's discretion.)
- **Three-state mapping (mapped / no-equivalent / unmapped) + formal coverage report** — considered and
  deferred (D-12 chose two-state). Revisit if scoring/reporting later needs to prove deliberate gaps.
- **Seeding SQLite as a standalone persisted store wired into the broader data model** — Phase 3 owns the
  full data-model + persistence layer; Phase 1 builds only the catalog/crosswalk SQLite needed to query.

</deferred>

---

*Phase: 1-Standards-as-Data + Crosswalk Foundation*
*Context gathered: 2026-06-05*
