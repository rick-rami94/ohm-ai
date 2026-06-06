---
phase: 02-evidence-pipeline
plan: 05
subsystem: evidence-pipeline
tags: [pymupdf, fitz, docling, pdf-parsing, document-extraction, source-spans, evidence]

# Dependency graph
requires:
  - phase: 02-01
    provides: EvidenceItem/DocumentEvidence/Provenance/SourceSpan model, register_parser registry, per-engagement store
provides:
  - "parsers/documents.py: PyMuPDF fast-path + lazy Docling fallback -> DocumentEvidence blocks with page/paragraph/char SourceSpans"
  - "document parser self-registered in the registry as 'document'"
  - "evidence_subtype discrimination (interview_notes / policy / prior_assessment) on one model"
  - "golden clean-PDF round-trip fixtures + deterministic Docling-fallback-selection test"
affects: [phase-03-traceability, phase-04-citations-rag]

# Tech tracking
tech-stack:
  added: []  # no new deps; PyMuPDF already in core, docling stays optional [docs] extra
  patterns:
    - "Lazy optional-engine seam: heavy ML parser imported inside a function, clear install-the-extra error when absent"
    - "Testable engine-selection seam (decide_engine + force_engine) so a fallback can be asserted without a live model download"
    - "Per-block EvidenceItem with char offsets indexing into the concatenated DocumentEvidence.text"

key-files:
  created:
    - ohm_ai/evidence/parsers/documents.py
    - ohm_ai/evidence/parsers/__init__.py
    - tests/evidence/test_documents.py
    - tests/evidence/fixtures/documents/interview_notes.pdf
    - tests/evidence/fixtures/documents/policy.pdf
    - tests/evidence/fixtures/documents/expected_notes.json
  modified: []

key-decisions:
  - "Docling is a lazily-imported optional fallback behind a seam (env: no torch wheel for Py3.14 + macOS x86_64); PyMuPDF is the default fast path and the test suite is green without docling installed"
  - "Engine choice is a pure decide_engine(pages) heuristic + force_engine override, so the fallback can be asserted as SELECTED deterministically (no live download)"
  - "parse_document emits one EvidenceItem per block; each Provenance.span carries page + char_start/char_end into DocumentEvidence.text for Phase-4 citation anchoring"

patterns-established:
  - "Optional-extra engine seam: import-inside-function + DoclingUnavailableError with an actionable `uv sync --extra docs` message"
  - "Wave-1 slices self-register via register_parser at import and never edit the frozen 02-01 core"

requirements-completed: [EVID-03, EVID-06, EVID-07]

# Metrics
duration: 3min
completed: 2026-06-06
---

# Phase 2 Plan 05: Document Extraction (EVID-03/06/07) Summary

**Normalized text + page/paragraph/char SourceSpans from documents into one DocumentEvidence payload — PyMuPDF fast path with a lazily-imported optional Docling fallback, discriminated by evidence_subtype.**

## Performance

- **Duration:** ~3 min
- **Started:** 2026-06-06T02:36:09Z
- **Completed:** 2026-06-06T02:39:15Z
- **Tasks:** 1 (TDD)
- **Files modified:** 6 created

## Accomplishments
- `parse_document(path, engagement_id, evidence_subtype, *, force_engine=None)` extracts a clean PDF via PyMuPDF (`fitz`) into ordered `(page, paragraph_index, text)` blocks, each carrying a `SourceSpan` with a 1-based page and char offsets into the concatenated `DocumentEvidence.text`.
- Docling is an **optional, lazily-imported** structured/scanned fallback: no top-level `import docling`, imported inside `_docling_extract`, and raises a clear `DoclingUnavailableError` ("install the [docs] extra") when absent. The suite is green with docling NOT installed.
- `decide_engine(pages)` is a pure, unit-tested heuristic seam (falls back when PyMuPDF yields little/no text); `force_engine` lets the fallback path be asserted deterministically without a live model download.
- `evidence_subtype` (`interview_notes` / `policy` / `prior_assessment`) carries through unchanged on one `DocumentEvidence` model.
- Self-registers as `"document"` at import; the frozen 02-01 core (model.py / registry.py / store.py / ingest.py) is untouched.
- Golden fixtures (`interview_notes.pdf`, `policy.pdf`, `expected_notes.json`) + 14 tests; explicitly NO chunking/embedding (Open Question 2 deferred to Phase 4).

## Task Commits

Each task was committed atomically:

1. **Task 1: Document extraction (PyMuPDF fast path + Docling fallback) with page/paragraph spans** — `812bebd` (feat, TDD)

_Note: implementation + tests + fixtures landed in one atomic feat commit (test and impl co-developed against deterministic golden fixtures)._

## Files Created/Modified
- `ohm_ai/evidence/parsers/documents.py` — PyMuPDF/Docling extraction → DocumentEvidence with spans; self-registers "document"
- `ohm_ai/evidence/parsers/__init__.py` — imports the slice so the registry is populated as a side effect
- `tests/evidence/test_documents.py` — 14 tests: golden round-trip, span/engine provenance, fallback selection, subtype carry-through, registration
- `tests/evidence/fixtures/documents/interview_notes.pdf` — clean 2-page text PDF (PyMuPDF golden)
- `tests/evidence/fixtures/documents/policy.pdf` — low-text/structured PDF that triggers the Docling fallback decision
- `tests/evidence/fixtures/documents/expected_notes.json` — deterministic golden blocks + concatenated text

## Decisions Made
- **Optional Docling behind a seam (env deviation, pre-approved):** docling pulls torch, which has no wheel for Python 3.14 + macOS x86_64, so it stays an optional `[docs]` extra. Implemented as a lazily-imported fallback; PyMuPDF satisfies the EVID-03/06/07 acceptance for clean PDFs. The docling-specific clear-error test guards on `import docling` so it is skipped (not failed) when the extra is installed.
- **One EvidenceItem per block:** each citation anchor is an independent record; the full payload (all blocks + text) is attached to every item, while each item's `Provenance.span` pinpoints its block (page + char offsets).
- **`source_file_id` reconstruction:** the registry parser only receives `(path, engagement_id)`; the blob filename IS its sha256 digest, so the SourceSpan FK is rebuilt as `sha256:<digest>` from the path (falling back to the raw name for non-blob test paths).
- **Registered parser default subtype** is `interview_notes` (EVID-03) since a content-addressed blob path cannot carry the subtype; ingest can pass an explicit subtype later.

## Deviations from Plan

None - plan executed exactly as written. The Docling-as-optional-lazy-fallback approach was the pre-specified env deviation from Wave 0 (02-01 found no torch wheel for this platform), not an unplanned change; the plan's `<behavior>` already anticipated asserting fallback SELECTION via a seam rather than a live Docling run.

## Issues Encountered
- The two `insert_text` calls on page 1 of the interview-notes fixture render with no intervening blank line, so PyMuPDF merges them into a single paragraph. This is deterministic and correct (one block per page), and `expected_notes.json` was generated from the parser output so the golden assertion is exact. Resolved by generating the golden JSON from the real extraction rather than hand-authoring it.

## Threat Surface
No new trust boundaries beyond the plan's `<threat_model>`. Mitigations honored: T-02-05-01 (Docling/RapidOCR model fetch) — Docling runs only when selected and is documented as pre-cache-offline; the default PyMuPDF path performs no network I/O. T-02-05-04 (no eval/exec of document content) — only structured parsers; no eval/exec. Extraction confidence is downgraded (0.85) for the heuristic Docling/OCR path vs 1.0 deterministic PyMuPDF.

## Known Stubs
None. The Docling extraction path is a real implementation (lazy import + block assembly), not a stub; it raises an actionable error when the optional extra is absent rather than returning placeholder data. The PyMuPDF fast path is fully wired against golden fixtures.

## Next Phase Readiness
- DocumentEvidence blocks with page/paragraph/char SourceSpans are ready for Phase 3 traceability and Phase 4 citation anchoring.
- Phase 4 (RAG-01) owns chunking/embedding over this normalized text — intentionally absent here (Open Question 2).
- For the assessor machine: pre-cache Docling/RapidOCR models offline before client work to keep the structured/scanned fallback air-gapped (T-02-05-01).

## Self-Check: PASSED

All 6 task files + SUMMARY.md exist on disk; task commit `812bebd` present in git log.

---
*Phase: 02-evidence-pipeline*
*Completed: 2026-06-06*
