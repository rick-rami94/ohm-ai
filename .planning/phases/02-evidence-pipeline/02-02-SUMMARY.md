---
phase: 02-evidence-pipeline
plan: 02
subsystem: evidence-pipeline-assets
tags: [evid-02, evid-10, parser, pandas, openpyxl, column-mapping, provenance, tdd]
requires:
  - "ohm_ai.evidence.model: EvidenceItem/Asset/Provenance/SourceSpan/ReviewStatus (frozen 02-01 contract)"
  - "ohm_ai.evidence.registry: register_parser seam"
  - "ohm_ai.evidence.review: ColumnMapping + set_column_mapping + register_remap_hook seam"
  - "ohm_ai.evidence.errors: UnknownSchemaError"
provides:
  - "ohm_ai.evidence.parsers.assets: parse_assets (registry entrypoint) — CSV/XLSX -> normalized Asset EvidenceItems with provenance + raw_row (EVID-02)"
  - "ohm_ai.evidence.parsers.assets: propose_mapping — fuzzy header match + unmapped_columns surfacing (EVID-10, never silently drop)"
  - "ohm_ai.evidence.parsers.assets: apply_mapping — re-normalize from raw_row; registered as the review.set_column_mapping remap hook (review_status->corrected)"
  - "asset_inventory parser self-registered into the 02-01 registry (ingest dispatch works without editing ingest.py)"
affects:
  - "Phase 3 traceability + Phase 4 agents read normalized Asset EvidenceItems via the EvidenceItem surface"
  - "Phase 9 UI will drive propose_mapping/set_column_mapping for the assessor column-confirm flow"
tech-stack:
  added: []
  patterns:
    - "parser self-registration at import (register_parser + register_remap_hook side effects)"
    - "opaque-string tabular reads (dtype=str, keep_default_na=False) — untrusted-cell safety"
    - "raw_row as durable verbatim anchor enabling lossless column re-normalization"
    - "auto-propose-mapping + surface unmapped_columns (no silent column guessing)"
key-files:
  created:
    - ohm_ai/evidence/parsers/__init__.py
    - ohm_ai/evidence/parsers/assets.py
    - tests/evidence/test_assets.py
    - tests/evidence/fixtures/assets/input.csv
    - tests/evidence/fixtures/assets/input.xlsx
    - tests/evidence/fixtures/assets/expected.json
  modified: []
decisions:
  - "ColumnMapping (frozen 02-01) only carries name/ip/asset_type/zone/criticality — so vendor/purdue_level are NOT mappable through the EVID-10 contract. The fixture's 'Vendor' column is therefore surfaced as unmapped (not silently mapped); its verbatim value is preserved in raw_row. This respects the frozen contract rather than widening it."
  - "charset_normalizer is not installed in the env; encoding handling uses BOM-aware utf-8-sig with a latin-1 fallback (then errors=replace) — no new dependency added (Pitfall 6 satisfied without a package install)."
  - "apply_mapping is the item-level re-normalization hook (item, mapping) -> item matching review.RemapHook; it re-reads from the preserved raw_row so remapping is lossless. The df->items build path is parse_assets' internal loop."
  - "Source-row numbering is 1-based INCLUDING the header (header=row 1, first data row=row 2), recorded in Provenance.span.row."
metrics:
  duration: ~12m
  completed: 2026-06-05
  tasks: 1
  files: 6
  tests: 8
---

# Phase 2 Plan 02: Asset Inventory Slice (EVID-02 + EVID-10) Summary

The EVID-02 asset-inventory vertical slice plus the EVID-10 column-mapping correction: `parsers/assets.py` ingests CSV/XLSX into normalized provenance-stamped `Asset` EvidenceItems, auto-proposes a `ColumnMapping` (surfacing unmapped columns so nothing is silently dropped), and lets an assessor remap columns to re-normalize from the preserved `raw_row` (`review_status -> corrected`). Self-registers into the frozen 02-01 registry; 8 new tests green, full suite 41 passed, ruff clean, zero edits to the 02-01 core.

## What Was Built

**Task 1 — golden fixtures + asset parser with column-mapping proposal (TDD; commits d7ebffb RED, 233fcd1 GREEN).**

Golden fixtures (`tests/evidence/fixtures/assets/`): `input.csv` and a byte-valid `input.xlsx` (generated via openpyxl) with the same three asset rows and realistic-but-messy OT headers — `Device Name`, `IP Addr`, `Type`, `Vendor`, `Zone`, `Crit`, plus one extra `Notes` column. `expected.json` holds the hand-authored normalized `Asset` payloads (deterministic) and the expected `unmapped_columns` (`Vendor`, `Notes`).

`parsers/assets.py`:
- `load_assets(path) -> (DataFrame, ColumnMapping)` — `pandas.read_excel(engine="openpyxl", read_only=True)` for `.xlsx/.xlsm` else `pandas.read_csv` with BOM-aware `utf-8-sig` and a `latin-1` fallback (Pitfall 6). All cells read as opaque strings (`dtype=str, keep_default_na=False`) — empty cells become `""`, never NaN — so `raw_row` is a faithful `dict[str, str]` (threat T-02-02). Raises `UnknownSchemaError` only when the sheet is empty/unreadable; an unknown extra column is surfaced, not fatal.
- `propose_mapping(headers) -> ColumnMapping` — normalizes each header (lowercase, strip, `_`→space) and matches against a synonym table for the five mappable fields (`name/ip/asset_type/zone/criticality`); every unmatched header lands in `unmapped_columns` (EVID-10: never silently drop).
- `apply_mapping(item, mapping) -> item` — re-normalizes an `Asset` losslessly from its preserved `raw_row`, registered as the `review.set_column_mapping` remap hook so an assessor remap flips `review_status -> corrected`.
- `parse_assets(path, engagement_id) -> list[EvidenceItem]` — the registry entrypoint matching the `(path, engagement_id)` `Parser` signature; stamps each item with a `Provenance`/`SourceSpan` carrying its 1-based source row and keeps `raw_row` verbatim.

Self-registration at import: `register_parser("asset_inventory", parse_assets)` and `register_remap_hook(apply_mapping)` — no edits to `ingest.py`/`registry.py`/`review.py`/`model.py`.

## Must-Have Truths (verified)

- A golden asset CSV/XLSX parses into the expected normalized `Asset` EvidenceItems — `test_parse_csv_matches_golden`, `test_parse_xlsx_matches_csv_and_golden` (engine parity asserted) green.
- An auto-proposed `ColumnMapping` surfaces unmapped columns so nothing is silently dropped — `test_propose_mapping_surfaces_unmapped_columns` (`unmapped_columns == ["Vendor", "Notes"]`) green.
- An assessor-supplied column remap re-normalizes the assets and sets `review_status=corrected` — `test_apply_mapping_renormalizes_from_raw_row` + `test_set_column_mapping_remap_sets_corrected` green.
- Every `Asset` record carries a `SourceSpan` with its source row — `test_every_asset_has_provenance_row_and_parser` + `test_raw_row_preserved_verbatim` green.

## Threat Mitigations Applied

- **T-02-01 (DoS, xlsx):** `read_only=True` openpyxl workbook access bounds memory on large/hostile workbooks; ingest size cap (02-01 `store_blob`) still gates bytes upstream.
- **T-02-02 (read_csv option injection):** cells read as opaque strings, no converters/`engine="python"` tricks on untrusted input; all values flow verbatim into `raw_row`.
- **T-02-03 (silent column drop):** `unmapped_columns` surfaced in the proposed `ColumnMapping`; assessor remap/confirm required before normalized data is trusted (EVID-10).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `charset_normalizer` not installed; used stdlib encoding fallback instead.**
- **Found during:** Task 1 (encoding handling per Pitfall 6).
- **Issue:** 02-RESEARCH Pitfall 6 suggests `charset-normalizer` for encoding detection, but it is not importable in this env, and installing a package is excluded from auto-fix (slopsquat guard).
- **Fix:** Implemented BOM-aware `utf-8-sig` read with a `latin-1` fallback, then `errors="replace"` as a last resort — satisfies Pitfall 6 (BOM + non-UTF-8 tolerance, `raw_row` kept for re-decode) without adding a dependency. No package installed.
- **Files modified:** ohm_ai/evidence/parsers/assets.py
- **Commit:** 233fcd1

### Contract-respecting design choice (not a deviation)

`ColumnMapping` (frozen 02-01) has no `vendor`/`purdue_level` fields, so those Asset fields are intentionally NOT mapped through the EVID-10 contract — the fixture's `Vendor` column is surfaced as unmapped (verbatim value preserved in `raw_row`). Widening `ColumnMapping` would require editing the frozen `review.py`, which is prohibited; the contract is respected instead.

## TDD Gate Compliance

RED → GREEN observed: `test(02-02)` (d7ebffb) precedes `feat(02-02)` (233fcd1). RED failed via `ModuleNotFoundError: ohm_ai.evidence.parsers` (no implementation existed). No REFACTOR commit needed — code was clean and ruff-passing at GREEN.

## Verification

- `uv run pytest tests/evidence/test_assets.py -x -q` → 8 passed
- `uv run pytest -q` → 41 passed (33 prior + 8 new; no regressions)
- `uv run ruff check ohm_ai/evidence/parsers tests/evidence/test_assets.py` → All checks passed
- `grep -q 'register_parser("asset_inventory"' ohm_ai/evidence/parsers/assets.py` → present (self-registration)
- `git diff --name-only <base> HEAD -- ohm_ai/evidence/{model,registry,review,store,ingest,isolation,errors}.py` → empty (frozen core untouched)

## Known Stubs

None.

## Self-Check: PASSED

All 6 created artifacts exist on disk; both task commits (d7ebffb RED, 233fcd1 GREEN) found in git history.
