---
phase: 02-evidence-pipeline
plan: 01
subsystem: evidence-pipeline-core
tags: [scaffold, keystone, pydantic, sqlmodel, isolation, registry, ingest, review]
requires: []
provides:
  - "ohm_ai.evidence.model: frozen EvidenceItem envelope + 5-payload discriminated union + Provenance/SourceSpan/ReviewStatus (EVID-09)"
  - "ohm_ai.evidence.isolation: per-engagement dir/db path + sha256 content-addressed, traversal-safe blob storage (EVID-01)"
  - "ohm_ai.evidence.store: per-engagement evidence.sqlite (SQLModel); engagement_id on every row; no all-engagements read path (EVID-01)"
  - "ohm_ai.evidence.registry: register_parser/get_parser extension seam (fail-loud on unknown type)"
  - "ohm_ai.evidence.ingest: ingest_file end-to-end (blob -> type-detect -> dispatch -> persist)"
  - "ohm_ai.evidence.review: EVID-10 ColumnMapping + confirm/reject/set_column_mapping/list_unreviewed backend contract + remap-hook seam"
  - "ohm_ai.evidence.errors: UnknownDialectError/UnknownSchemaError/TopologyNotConfirmedError/UnknownEvidenceTypeError"
  - "uv project scaffold: pyproject.toml (pinned deps + ruff + pytest), tests/conftest.py fixtures, fixtures dir"
affects:
  - "All Wave-1 evidence-type slices (02-02..02-06) import this frozen contract and self-register parsers via the registry"
  - "Phase 3 traceability builds on the per-engagement evidence.sqlite (Open Q1 boundary)"
tech-stack:
  added: [uv, "pydantic==2.13.4", "sqlmodel==0.0.38", "pandas==3.0.3", "lxml==6.1.1", "ciscoconfparse2==0.9.18", "openpyxl==3.1.5", "pymupdf==1.27.2.3", "defusedxml==0.7.1", "python-dateutil==2.9.0.post0", ruff, pytest, pytest-asyncio]
  patterns: ["envelope + discriminated payload union (Field(discriminator='kind'))", "sha256 content-addressed blob storage", "per-engagement sqlite isolation", "parser-dispatch registry seam", "review_status backend state machine"]
key-files:
  created:
    - pyproject.toml
    - uv.lock
    - .gitignore
    - ohm_ai/__init__.py
    - ohm_ai/evidence/__init__.py
    - ohm_ai/evidence/model.py
    - ohm_ai/evidence/errors.py
    - ohm_ai/evidence/isolation.py
    - ohm_ai/evidence/store.py
    - ohm_ai/evidence/registry.py
    - ohm_ai/evidence/ingest.py
    - ohm_ai/evidence/review.py
    - tests/__init__.py
    - tests/conftest.py
    - tests/evidence/__init__.py
    - tests/evidence/test_model.py
    - tests/evidence/test_isolation.py
    - tests/evidence/test_store.py
    - tests/evidence/test_review.py
    - tests/evidence/fixtures/.gitkeep
  modified: []
decisions:
  - "Open Q1 (persistence boundary): Phase 2 persists EvidenceItems to a per-engagement evidence.sqlite as a thin envelope row (scalars + item_json source-of-truth) so Phase 3 can ADD tables without migrating evidence rows. Documented in store.py docstring."
  - "Open Q2 (embedding): NO embedding/LanceDB/vector deps added — deferred to Phase 4 RAG-01. Verified absent from pyproject.toml."
  - "docling (->torch) and rapidocr-onnxruntime (->onnxruntime) moved to optional [docs]/[ocr] extras: neither has a Python 3.14 + macOS x86_64 wheel. Deterministic keystone core needs neither; document/OCR slices install the extra on a supported platform or fall back to PyMuPDF/Tesseract."
  - "ReviewStatus uses StrEnum (Python 3.11+ idiom) rather than (str, Enum) — identical serialization, satisfies ruff UP042."
metrics:
  duration: ~25m
  completed: 2026-06-05
  tasks: 3
  files: 20
  tests: 33
---

# Phase 2 Plan 01: Evidence Pipeline Keystone Summary

Greenfield uv scaffold plus the frozen `EvidenceItem` contract and the keystone evidence slice: per-engagement isolation + sha256 blob storage (EVID-01), per-engagement SQLite persistence, an extensible parser-dispatch registry, the `ingest_file` end-to-end entrypoint, and the EVID-10 assessor review/correction backend contract — 33 tests green, ruff clean, no LLM/embedding code.

## What Was Built

**Task 1 — uv scaffold + test infra (commit 298a427).** Initialized a uv project (Python 3.14) with `pyproject.toml` pinning the deterministic core stack at the 02-RESEARCH versions, plus `[tool.pytest.ini_options]` (testpaths, asyncio auto) and a `[tool.ruff]` block. Created the `ohm_ai/` + `ohm_ai/evidence/` packages, the `tests/` tree, a `.gitignore` (engagements/, .venv, caches), and `tests/conftest.py` with the `tmp_engagement_root` fixture + a `golden_fixture` loader. No embedding/LanceDB deps (Open Q2).

**Task 2 — keystone model + isolation + errors (TDD; commits 39cd706 RED, ca94bed GREEN).** `model.py` implements the `EvidenceItem` envelope + the five-payload discriminated union (`Asset`/`FirewallRuleIR`/`VulnFinding`/`DocumentEvidence`/`TopologyDraft`) keyed on `kind`, with `Provenance`/`SourceSpan` (required `source_file_id`, non-empty `parser_version`) and the `ReviewStatus` enum. `isolation.py` provides `engagement_dir`/`engagement_db_path` and a sha256 content-addressed `store_blob` whose on-disk filename is the digest (declared filename is metadata only → traversal/zip-slip safe), with a 200MB size cap. `errors.py` declares the four fail-loud exception types.

**Task 3 — store + registry + ingest + review (TDD; commits f0375f4 RED, 4cfa7d7 GREEN).** `store.py` is a per-engagement `evidence.sqlite` (SQLModel) where `engagement_id` is mandatory + indexed on every row and every read requires an `engagement_id` (no all-engagements path) — the EVID-01 enforcement point. `registry.py` is the `register_parser`/`get_parser` seam (fail-loud on unknown type). `ingest.py` stores the blob, detects `evidence_type`, dispatches through the registry (no log-and-continue), and persists engagement-stamped items. `review.py` is the EVID-10 contract: `ColumnMapping` + `list_unreviewed`/`confirm_item`/`reject_item`/`set_column_mapping` state machine, plus a remap-hook seam the assets slice (02-02) fills.

## Must-Have Truths (verified)

- An assessor can create an engagement that isolates one client's evidence from all others — per-engagement sqlite + dir; `test_cross_engagement_isolation` green.
- A raw evidence file ingested becomes a persisted `EvidenceItem` carrying `engagement_id` + `Provenance` — `test_ingest_persists_isolated_items` green.
- A query scoped to engagement A never returns engagement B's items — `test_cross_engagement_isolation` green.
- `review_status` transitions unreviewed → corrected/confirmed/rejected via a backend contract (no UI) — `test_review.py` green.
- Every `EvidenceItem` round-trips: `model_validate(model_dump()) == item` for all 5 kinds — `test_evidence_item_round_trips` green.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] docling/rapidocr-onnxruntime have no Python 3.14 + macOS x86_64 wheel**
- **Found during:** Task 1 (`uv sync`)
- **Issue:** `docling==2.97.0` pulls `torch==2.12.0` and `rapidocr-onnxruntime==1.4.4` pulls `onnxruntime`, neither of which publishes a wheel for the current interpreter+platform (cp314 / macOS x86_64). `uv sync` aborted, blocking the entire scaffold.
- **Why not a package-substitution checkpoint:** Both packages are the exact, slopcheck-OK, CLAUDE.md-locked names from the plan — nothing hallucinated or renamed. This is a platform wheel-availability constraint, not a suspicious install. No alternative package was introduced.
- **Fix:** Moved `docling` to an optional `[project.optional-dependencies] docs` extra and `rapidocr-onnxruntime` to an `ocr` extra, both pinned at the verified versions. The deterministic keystone core (this plan) depends on neither; the document slice (02-03/06/07) and diagram slice (02-08) install `ohm-ai[docs]`/`ohm-ai[ocr]` on a supported platform, with PyMuPDF/Tesseract fallbacks already documented in 02-RESEARCH Environment Availability.
- **Files modified:** pyproject.toml
- **Commit:** 298a427

**2. [Rule 1 - Lint] ReviewStatus(str, Enum) → StrEnum**
- **Found during:** Task 2 (ruff check)
- **Issue:** ruff UP042 flagged `class ReviewStatus(str, Enum)`.
- **Fix:** Switched to `StrEnum` (Python 3.11+); serialization is identical, round-trip tests still green.
- **Files modified:** ohm_ai/evidence/model.py
- **Commit:** ca94bed

## TDD Gate Compliance

Both TDD tasks followed RED → GREEN: `test(02-01)` commits (39cd706, f0375f4) precede their `feat(02-01)` commits (ca94bed, 4cfa7d7). No REFACTOR commits were needed (code was clean at GREEN).

## Verification

- `uv run pytest -q` → 33 passed
- `uv run ruff check ohm_ai tests` → All checks passed
- `uv run python -c "import ohm_ai, ohm_ai.evidence"` → exits 0
- No `lancedb`/`sentence-transformers`/embedding dep in pyproject.toml (Open Q2 enforced)
- No raw evidence content logged in review.py/ingest.py (grep clean; logs ids/provenance only)

## Known Stubs

None. `review.py` exposes a `register_remap_hook` seam that the assets slice (02-02) fills — this is an intentional extension point, not a stub: the review state machine is fully functional without it (it is a no-op pass-through until a hook is registered).

## Notes for Downstream Slices

- The five payload classes are declared but their per-type parsing logic lives in the owning Wave-1 slice. Slices import from `ohm_ai.evidence.model` and self-register via `ohm_ai.evidence.registry.register_parser(evidence_type, fn)`; they MUST NOT modify model.py/registry.py/store.py/ingest.py/review.py/isolation.py/errors.py.
- A parser signature is `Callable[[Path, str], list[EvidenceItem]]` = `(blob_path, engagement_id)`; it must stamp each item with the passed `engagement_id` + a full `Provenance`.
- `ingest.detect_evidence_type` currently maps by extension + a Nessus XML content sniff; slices that need finer content sniffing can pass `evidence_type=` explicitly to `ingest_file`.

## Self-Check: PASSED

All 10 created artifacts exist on disk; all 5 task commits (298a427, 39cd706, ca94bed, f0375f4, 4cfa7d7) found in git history.
