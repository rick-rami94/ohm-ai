---
phase: 01-standards-as-data-crosswalk-foundation
plan: 01
subsystem: standards
tags: [standards-as-data, crosswalk, sqlite, sqlmodel, pydantic, csf-2.0, iec-62443, walking-skeleton]
requires: []
provides:
  - "ohm_ai.standards public API: get_requirement, list_by_framework, to_csf, to_62443"
  - "deterministic seeds->SQLite build (ohm-standards build) with load-time CSF allow-list gate"
  - "Requirement / CrosswalkEdge / DatasetVersion SQLModel schema + Relationship enum"
  - "fixture CSF 2.0 allow-list + GOVERN-aware gate mechanism (full 106 lands in Plan 01-02)"
affects:
  - "Plan 01-02 (full 106-id CSF allow-list + count assertions pours into this gate)"
  - "Plan 01-03 (full 62443 ID skeleton + Rick-authored rubric pours into these seeds)"
  - "Plan 01-04 (OLIR-bridged + hand-curated crosswalk pours into crosswalk.csv)"
  - "every later phase consumes the catalog query API + crosswalk resolver"
tech-stack:
  added: [pyyaml==6.0.3]
  patterns:
    - "RESEARCH Pattern 1: single SQLModel class = Pydantic seed schema + SQLite row"
    - "RESEARCH Pattern 3: deterministic idempotent drop+rebuild, stable sort, no row timestamps"
    - "yaml.safe_load only (never yaml.load) — security gate"
key-files:
  created:
    - ohm_ai/standards/__init__.py
    - ohm_ai/standards/models.py
    - ohm_ai/standards/allowlist.py
    - ohm_ai/standards/build.py
    - ohm_ai/standards/catalog.py
    - ohm_ai/standards/crosswalk.py
    - ohm_ai/standards/data/seeds/62443_3_3.yaml
    - ohm_ai/standards/data/seeds/62443_3_2.yaml
    - ohm_ai/standards/data/seeds/62443_2_1.yaml
    - ohm_ai/standards/data/seeds/nist_csf_2_0.yaml
    - ohm_ai/standards/data/seeds/crosswalk.csv
    - ohm_ai/standards/data/reference/csf_2_0_allowlist.json
    - tests/standards/conftest.py
    - tests/standards/test_allowlist_gate.py
    - tests/standards/test_build_determinism.py
    - tests/standards/test_crosswalk.py
    - tests/standards/test_catalog.py
  modified:
    - pyproject.toml
    - .gitignore
decisions:
  - "Relationship modeled as enum.StrEnum (not str+Enum) to satisfy project ruff UP042; values still serialize as plain strings"
  - "Adapted Task 1 to the pre-existing project (Phase 02 evidence package already present): added standards/ package + ohm-standards console script + pyyaml dep rather than uv-init from scratch"
  - "Implemented catalog.py/crosswalk.py in Task 2 (re-exported by __init__) and the conftest fixture in Task 3, slightly ahead of the plan's task numbering, to keep imports/fixtures coherent at each commit"
metrics:
  duration_minutes: 7
  completed: 2026-06-06
  tasks: 4
  files: 18
  tests: 24
---

# Phase 1 Plan 01: Standards-as-Data Crosswalk Foundation (Walking Skeleton) Summary

> **⚠️ PARTLY SUPERSEDED by ADR-001 (NIST re-base, 2026-06-25).** The vertical spine (seeds →
> validation → CSF allow-list gate → SQLite build → catalog query → crosswalk resolver) carries
> over, but the 62443-specific model fields and the `to_62443` / 62443↔CSF crosswalk API were
> retired/generalized to NIST (CSF 2.0 ↔ 800-53). See `.planning/decisions/ADR-001-nist-rebase.md`
> and plan 01-05.

Stood up the thin-but-complete `ohm_ai/standards/` vertical spine — seed files → Pydantic validation → load-time CSF allow-list gate → deterministic SQLite build → catalog query API → bidirectional crosswalk resolver — proven end-to-end on a tiny fixture set with a green 24-test Wave 0 suite, no LLM and no network at runtime.

## What Was Built

- **Models (`models.py`)** — `Requirement`, `CrosswalkEdge`, `DatasetVersion` as `SQLModel(table=True)` classes (RESEARCH Pattern 1) plus a `Relationship` StrEnum. Implements D-03 (rich per-record metadata: SL applicability for -3-3, function+category for CSF, maturity for -2-1), D-06/D-11/D-13 (typed relationship + rationale + full provenance lineage per edge), and the nullable `verbatim_source_ref` Phase-4 seam (empty now).
- **Allow-list gate (`allowlist.py`)** — `load_csf_allowlist()` + GOVERN-aware `gate_csf_ids()` (D-10). Raises on any referenced CSF id outside the allow-list, and raises if the allow-list itself lacks a `GV.*` id (catches a withdrawn CSF 1.1 export).
- **Deterministic build (`build.py`)** — `build(db_path, seed_dir, allowlist_path)`: `yaml.safe_load` catalog seeds + stdlib `csv` crosswalk, Pydantic-validate, gate every CSF id referenced in catalog + crosswalk, drop+recreate tables, insert in stable sort order with **no embedded timestamps** (D-08), write `DatasetVersion` rows (D-09). `main()` backs the `ohm-standards` console entry point.
- **Query + resolver (`catalog.py` / `crosswalk.py`)** — `get_requirement` / `list_by_framework` and the bidirectional `to_csf` / `to_62443` resolver — pure `select()` SQL, no LLM (Anti-Pattern 1), deterministically ordered.
- **Fixture data** — a few representative records per framework (SR/ZCR/SPE/CSF), a committed fixture CSF allow-list with a `GV.*` id + provenance note, and 5 crosswalk edges (many-to-many `SR 1.1`, one `bridged_from_1_1=true`). All 62443 rubric prose is freshly-authored `PLACEHOLDER` text — zero verbatim 62443.
- **Wave 0 test suite** — `test_catalog` (SC1 + SC2 no-verbatim), `test_crosswalk` (SC3 bidirectional/many-to-many/provenance/deterministic), `test_allowlist_gate` (SC4, incl. the load-bearing planted-withdrawn-id `ID.GV-01`/`PR.AC-01` rejection + end-to-end build gate), `test_build_determinism` (D-08), and a `catalog_db` conftest fixture that builds isolated temp DBs.

## Load-Bearing Correctness Control (verified green)

The CSF allow-list gate rejects withdrawn CSF 1.1 ids. `test_allowlist_gate.py` plants `ID.GV-01` and `PR.AC-01` and asserts both `gate_csf_ids` and an end-to-end `build()` raise `ValueError`; a doctored allow-list with no `GV.*` is also rejected. The gate is NOT stubbed as always-pass. The full 106-id real allow-list + count assertions land in Plan 01-02.

## Verification

- `uv run ohm-standards build` → materializes `ohm_ai/standards/data/catalog.db` (gitignored, rebuildable, D-08).
- `uv run pytest tests/standards -q` → **24 passed**.
- `uv run pytest -q` (whole project) → **143 passed, 1 skipped** (pre-existing OCR skip, out of scope) — no regression to the existing evidence package.
- `uv run ruff check .` → clean.
- Public API `get_requirement, list_by_framework, to_csf, to_62443` importable from `ohm_ai.standards`.
- `grep -rn "yaml.load(" ohm_ai/` → none (only `yaml.safe_load`). No `httpx/requests/openai/ollama` import in the resolver.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `Relationship(str, Enum)` tripped project ruff UP042**
- **Found during:** Task 2
- **Issue:** The plan's `<interfaces>` and RESEARCH Pattern 1 specify `Relationship(str, Enum)`, but the project's ruff config (`select = [..., "UP", ...]`) flags UP042 ("inherits from both `str` and `enum.Enum`"), failing the `ruff check` gate that CLAUDE.md mandates.
- **Fix:** Switched to `enum.StrEnum` (Python 3.11+, host is 3.14). Values still serialize as plain strings (`Relationship.equivalent == "equivalent"`), so SQLite storage and the resolver are unchanged.
- **Files modified:** `ohm_ai/standards/models.py`
- **Commit:** 3663420

### Scope/sequencing adaptations (not bugs)

- **Pre-existing project.** This is NOT a greenfield repo as the plan's Task 1 assumed — a Phase 02 evidence pipeline (`ohm_ai/evidence/`, 143 tests) already exists with a populated `pyproject.toml` and `uv.lock`. Task 1 was adapted to *add* the `standards/` package, the `ohm-standards` console script, the `pyyaml==6.0.3` explicit dependency, and the `catalog.db` gitignore entry — rather than `uv init` from scratch. No existing files were clobbered.
- **Module/fixture ordering.** `catalog.py` and `crosswalk.py` were created in Task 2 (they are re-exported by `__init__.py`, so a partial `__init__` would break `import ohm_ai.standards` at the Task 2 commit), and the `catalog_db` conftest fixture was implemented in Task 3 (the Task 3 tests depend on it). Both are pulled slightly ahead of the plan's task numbering to keep every commit's imports and fixtures coherent; their test assertions still land in Tasks 3-4 as planned.

### Authentication Gates
None.

## Known Stubs

The fixture CSF allow-list (9 ids) and the fixture seed set (a few records per framework) are **intentional skeleton fixtures**, not stubs to be wired — the Walking Skeleton proves the seams on a tiny set before breadth is authored. The full breadth is explicitly scheduled: full 106-id allow-list (Plan 01-02), full 62443 ID skeleton + Rick-authored rubric (Plan 01-03), full bridged/curated crosswalk (Plan 01-04). The allow-list *mechanism* and the planted-withdrawn-id rejection are fully implemented and green now — not stubbed.

The 62443 `rubric` fields carry `PLACEHOLDER — Rick authors in Plan 03` prose by design (D-02: tool scaffolds structure, Rick authors paraphrase). This is the copyright-safe posture, not a stub gap.

## Threat Flags

None — no new security surface beyond the plan's `<threat_model>`. All runtime modules are local-first (no network egress), `yaml.safe_load` only, parameterized SQLModel queries only, and the no-verbatim guard is structurally enforced.

## Self-Check: PASSED

- All created key files exist on disk (verified `models.py`, `build.py`, `crosswalk.csv`, `csf_2_0_allowlist.json`, `test_allowlist_gate.py`).
- All four per-task commits present in git: `25d55c3` (scaffold), `3663420` (models+build), `d7b9b80` (catalog/crosswalk/gate tests), `1bbcfaf` (determinism+no-verbatim tests).
