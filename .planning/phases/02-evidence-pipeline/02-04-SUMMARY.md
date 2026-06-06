---
phase: 02-evidence-pipeline
plan: 04
subsystem: evidence-pipeline / vuln-scan parsers (EVID-05)
tags: [evidence, vuln, nessus, tenable_ot, claroty, dragos, defusedxml, security]
requires:
  - "02-01: EvidenceItem/VulnFinding/Provenance model, register_parser registry, UnknownSchemaError"
provides:
  - "vuln_scan parser self-registered into the 02-01 registry (parse_vuln dispatcher)"
  - "defusedxml Nessus v2 parser (proven, XXE/bomb-safe)"
  - "best-effort Tenable.ot/Claroty CSV + Dragos JSON adapters (SCHEMA_UNVERIFIED)"
  - "single shared severity normalization table (normalize_severity)"
  - "pluggable VulnAdapter interface for future vendor hardening"
affects:
  - "Phase 3 traceability + Phase 4 citations consume VulnFindings via EvidenceItem"
tech-stack:
  added: []
  patterns:
    - "defusedxml.lxml.parse for all untrusted client XML (XXE/billion-laughs safe)"
    - "fail-loud UnknownSchemaError on unrecognized schema (never guess columns / silent [])"
    - "pluggable adapter registry; vendor hardening = edit module column-map + fixture"
    - "single shared severity table across all vendors (no per-vendor drift)"
key-files:
  created:
    - ohm_ai/evidence/parsers/__init__.py
    - ohm_ai/evidence/parsers/vuln/__init__.py
    - ohm_ai/evidence/parsers/vuln/severity.py
    - ohm_ai/evidence/parsers/vuln/nessus.py
    - ohm_ai/evidence/parsers/vuln/_csv_common.py
    - ohm_ai/evidence/parsers/vuln/adapters.py
    - ohm_ai/evidence/parsers/vuln/tenable_ot.py
    - ohm_ai/evidence/parsers/vuln/claroty.py
    - ohm_ai/evidence/parsers/vuln/dragos.py
    - ohm_ai/evidence/parsers/vuln/dispatch.py
    - tests/evidence/test_vuln.py
    - tests/evidence/fixtures/vuln/ (10 golden/negative fixtures)
  modified: []
decisions:
  - "defusedxml.lxml.parse kept (plan-mandated, fail-loud entity rejection) despite a 0.7.1 DeprecationWarning — a hardened bare-lxml parser does NOT raise on entities (silently empties them), so it cannot satisfy the XXE-safe fail-loud contract"
  - "Non-Nessus adapters set plugin_id=None (those exports carry no Nessus-style plugin id)"
  - "Severity table fails loud on unknown values rather than silently bucketing"
  - "Best-effort adapters use a shared _csv_common helper module to avoid a circular import with adapters.py"
metrics:
  duration: ~25m
  completed: 2026-06-05
  tasks: 2
  files: 22
  tests: 38
---

# Phase 2 Plan 4: Vuln-Scan Ingestion (EVID-05) Summary

EVID-05 delivered for all four named vendors: a defusedxml-hardened Nessus `.nessus` parser (the fully-proven path, XXE/billion-laughs safe) plus best-effort Tenable.ot CSV, Claroty CSV, and Dragos JSON adapters built from documented schemas, all producing normalized `VulnFinding`s through one shared severity table and a pluggable `VulnAdapter` interface that self-registers as `vuln_scan` into the 02-01 registry — unknown schemas fail loud.

## What Was Built

**Task 1 — Nessus + shared severity (proven path)**
- `severity.py::normalize_severity` — the SINGLE severity table for all four vendors (Nessus numeric 0-4 + string labels → info/low/medium/high/critical), fail-loud on unrecognized values.
- `nessus.py::parse_nessus` — `defusedxml.lxml.parse` walk of `Report→ReportHost→ReportItem` → `VulnFinding(source_tool="nessus")` wrapped in `EvidenceItem` with `Provenance` + verbatim `raw`. 256 MiB size cap as a DoS guard. The crafted `xxe_bomb.nessus` (external-entity + billion-laughs) is rejected, asserted.

**Task 2 — Adapters + dispatch + fail-loud (all four vendors)**
- `adapters.py` — `VulnAdapter` ABC (`source_tool`, `can_handle`, `parse`); `NessusAdapter` delegates to `parse_nessus`; ordered `ADAPTERS` list.
- `_csv_common.py` — injection-safe `pandas.read_csv` (`dtype=str`, no eval-y options, size cap), shared `build_item` (Provenance + engagement scope), CVE splitting, and fail-loud `assert_columns`.
- `tenable_ot.py` / `claroty.py` / `dragos.py` — best-effort adapters from documented schemas, each carrying `SCHEMA_UNVERIFIED = True` + a "schema unverified against a real export — harden when a real/sanitized sample arrives" docstring caveat; all use the shared `normalize_severity`; Dragos parses `last_seen` defensively with `python-dateutil`.
- `dispatch.py::parse_vuln` — format-detect routing (extension + content sniff), first matching adapter wins, else `UnknownSchemaError`. Self-registers `register_parser("vuln_scan", parse_vuln)` on import; the package `__init__` imports dispatch so import = registration.

## Verification

- `uv run pytest tests/evidence/test_vuln.py -q` → **38 passed**.
- Full repo suite → **71 passed** (no regressions to the 02-01 core).
- Golden round-trip asserted for ALL FOUR vendors (parsed fixture == `expected_*.json`).
- `test_xxe_safe` — XXE/bomb fixture rejected by defusedxml.
- `parse_vuln(unknown.csv)` and each adapter on mismatched columns → `UnknownSchemaError` naming the vendor.
- `ruff check ohm_ai/evidence/parsers/vuln tests/evidence/test_vuln.py` → clean.
- Greps confirmed: `defusedxml` in nessus, `schema unverified` in all 3 non-Nessus adapters, `register_parser("vuln_scan"` in dispatch, `class VulnAdapter` in adapters. No edits to `registry.py` / `model.py` / `STATE.md` / `ROADMAP.md`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Self-registration test could not observe re-registration**
- **Found during:** Task 2 (test run)
- **Issue:** `test_vuln_parser_self_registers` cleared the registry then `importlib.import_module`'d the already-imported package, which returns the cached module without re-running `register_parser` — the assertion failed even though production registration is correct (the package registers once at first import via `ingest`/normal startup).
- **Fix:** Switched the test to `importlib.reload(dispatch)` to force re-execution of the module-level `register_parser` call. Production behavior unchanged.
- **Files modified:** tests/evidence/test_vuln.py
- **Commit:** 84c74e6

### Threat-model mitigations applied (per plan `<threat_model>`)

- T-02-04-01/02 (XXE / bomb / DoS): defusedxml.lxml.parse + 256 MiB Nessus cap + 128 MiB CSV/JSON cap.
- T-02-04-03 (schema guessing): fail-loud `UnknownSchemaError` in every adapter + dispatch; never `[]`, never column guessing.
- T-02-04-04 (cell-as-code): `pandas.read_csv(dtype=str, keep_default_na=False, na_filter=False)`, no eval-y options, cells never eval'd or treated as formulas/paths.

## Known Stubs

The three non-Nessus adapters are **intentional best-effort** parsers, not silent stubs (Open Question 3 RESOLVED; user decision 2026-06-05 "Best-effort all four now", threat T-02-04-05 accept-with-control). Each is fully wired, round-trip tested against a representative documented-schema fixture, and fails loud on schema mismatch — but its column/field schema has **not** been validated against a real client export:

| File | Marker | Resolution |
|------|--------|-----------|
| ohm_ai/evidence/parsers/vuln/tenable_ot.py | `SCHEMA_UNVERIFIED = True` + docstring caveat | Replace `tenable_ot.csv` fixture with a real/sanitized export; update column constants |
| ohm_ai/evidence/parsers/vuln/claroty.py | `SCHEMA_UNVERIFIED = True` + docstring caveat | Replace `claroty.csv` fixture with a real/sanitized export; update column constants |
| ohm_ai/evidence/parsers/vuln/dragos.py | `SCHEMA_UNVERIFIED = True` + docstring caveat | Replace `dragos.json` fixture with a real/sanitized export; update field constants |

Hardening any vendor = edit that one module's column/field map + swap its fixture; no dispatch changes needed.

## Threat Flags

None — no new security surface beyond the plan's documented `<threat_model>` (the parser is read-only over content-addressed local blobs; no network, no new endpoints, no schema-at-trust-boundary changes).

## Self-Check: PASSED

All 12 declared files + 10 fixtures present on disk; all 4 task commits (a2cf56e, 34a3f8f, b085534, 84c74e6) exist in git history. 38 vuln tests + 71 full-suite tests green; ruff clean.
