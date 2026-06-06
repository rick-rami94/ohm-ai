# Walking Skeleton — Ohm AI (Standards-as-Data Spine)

**Phase:** 1
**Generated:** 2026-06-06

## Capability Proven End-to-End

> The smallest user-visible capability that exercises the full standards data stack.

A developer can run `uv run ohm-standards build` to materialize a SQLite catalog from git-tracked seed files, then call the public API — `get_requirement("SR 1.1")` returns a structured requirement record (stable ID, framework/edition metadata, authored-rubric slot), and `to_csf("SR 1.1")` returns a list of provenance-bearing crosswalk edges (each with `source`, `relationship`, `csf_version`) — with the CSF allow-list gate rejecting any non-CSF-2.0 subcategory ID at build time, and the full pytest suite green.

This phase has **no web UI** (UI is Phase 9) and **no LLM** (no agents until Phase 4). The "real interaction" proving the stack is the catalog query + the deterministic crosswalk resolve through the public Python API, plus the passing allow-list gate. The skeleton proves every architectural seam (seed → validate → gate → SQLite → query → resolve) works on a tiny fixture set before full breadth is authored.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Language / runtime | Python 3.14 | Project-mandated (CLAUDE.md); host has 3.14.3. |
| Package / env manager | `uv` 0.10.x | Project-mandated; lockfile-based, fast. |
| Lint + format | `ruff` 0.15.x via `uv run ruff` | Project-mandated; single tool. Not globally installed — run project-managed. |
| Test runner | `pytest` 9.0.x via `uv run pytest` | Project-mandated; deterministic data tests, no model mocking needed this phase. |
| Validation schema | Pydantic v2 (`pydantic` 2.13.x) | Project-mandated; one schema for seed validation AND DB rows. |
| ORM / persistence | SQLModel 0.0.38 over stdlib `sqlite3` | Project-mandated; same class is Pydantic model + SQLite table (Pattern 1). |
| Source-of-truth format | Git-tracked seed files (YAML for prose-bearing catalog records, CSV for the crosswalk edge table) → deterministic build → SQLite runtime (D-08) | YAML block scalars are cleanest for hand-authored rubric prose; CSV is most review-friendly for a flat edge list; SQLite is the single queryable runtime surface every later phase reads. |
| YAML parsing | `PyYAML` with `yaml.safe_load` only | Never `yaml.load` (deserialization RCE). Scan with slopcheck at install (`[ASSUMED]` until then). |
| Build determinism | Drop-and-rebuild SQLite from seeds, stable sort order, no embedded timestamps in rows (D-08, Pattern 3) | Enables content-hash-equality rebuild-determinism test. |
| CSF allow-list source | Vendored snapshot `csf_2_0_allowlist.json` (106 de-withdrawn IDs), committed; built once offline from the NIST JSON endpoint, never fetched at runtime | Local-first: zero runtime network egress. The de-withdrawal filter (`withdraw_reason`) is the load-bearing correctness detail. |
| Directory layout | `ohm_ai/standards/` package (`models.py`, `allowlist.py`, `build.py`, `catalog.py`, `crosswalk.py`, `scaffold.py`, `data/`) + `tests/standards/` | Follows the architecture research `standards/` sketch, adapted to the seed→SQLite build (D-08). `standards/` is a deterministic service agents *call*, deliberately outside any future `agents/`. |
| Build artifact policy | `catalog.db` is `.gitignore`d (rebuildable from seeds); seeds + `csf_2_0_allowlist.json` are the committed truth | D-08: SQLite is rebuildable; seeds are the diffable provenance history. |

## Stack Touched in Phase 1

- [x] Project scaffold (uv, `pyproject.toml`, package layout, ruff + pytest config, console entry point)
- [x] One real DB write — the deterministic build inserts requirement + crosswalk_edge + dataset_version rows into SQLite
- [x] One real DB read — `get_requirement(id)` / `to_csf(id)` query SQLite through the public API
- [x] One real interactive seam — the public Python API (`get_requirement`, `list_by_framework`, `to_csf`, `to_62443`) is the consumed contract (no UI this phase)
- [x] Local full-stack run command — `uv run ohm-standards build` then `uv run pytest -q` exercises seed→validate→gate→SQLite→query→resolve end-to-end

## Out of Scope (Deferred to Later Slices)

> Explicit minimalism boundary — prevents later phases re-litigating Phase 1.

- Any LLM / agent / RAG indexing (Phases 4+). This phase is pure deterministic data; no model is permitted.
- Bring-your-own-licensed-62443-copy ingestion + retrieval wiring (Phase 4). Phase 1 satisfies STD-02 only via zero-verbatim-text + authored rubric. A nullable `verbatim_source_ref` seam may exist now but is empty.
- Three-state crosswalk mapping (mapped / no-equivalent / unmapped) + formal coverage report — D-12 chose two-state (present = mapped, absent = unknown).
- SQLite wired into the broader engagement/finding data model + per-engagement isolation — Phase 3 owns the full persistence layer. Phase 1 builds only the catalog/crosswalk SQLite needed to query.
- Web UI, async jobs, scoring, reporting — later phases.

## Subsequent Slice Plan

Each later phase adds capability on top of this proven spine without altering its architectural decisions:

- **Phase 1 (breadth, after skeleton):** full CSF 2.0 106-subcategory catalog (Plan 02), full 62443-3-3/-3-2/-2-1 ID-skeleton + Rick's authored rubric (Plan 03), full OLIR-bridged + hand-curated crosswalk (Plan 04). The skeleton's seams are unchanged; only seed breadth grows.
- **Phase 2:** Evidence pipeline normalizes OT evidence into a common model; reads catalog metadata vocabulary.
- **Phase 3:** Traceability data model links finding → evidence → control ID+version (from this catalog) → score → run manifest.
- **Phase 4:** Zones & conduits RAG slice indexes the catalog into a vector store; the crosswalk resolver from this phase projects findings across frameworks.
- **Phases 5–9:** remaining agents, scoring (consumes this crosswalk), reporting, async, UI.
