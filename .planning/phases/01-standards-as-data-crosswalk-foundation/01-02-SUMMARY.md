---
phase: 01-standards-as-data-crosswalk-foundation
plan: 02
subsystem: standards
tags: [standards-as-data, csf-2.0, allow-list, de-withdrawal, catalog, sqlite, pytest-gate, public-domain]
requires:
  - "Plan 01-01 standards spine: allowlist.load_csf_allowlist/gate_csf_ids, build.build, catalog.list_by_framework/get_requirement, models.Requirement"
provides:
  - "vendored de-withdrawn 106-id CSF 2.0 allow-list (csf_2_0_allowlist.json) with provenance"
  - "scripts/build_csf_allowlist.py — one-time offline de-withdrawal builder (filters withdraw_reason)"
  - "full CSF 2.0 catalog seed (106 subcategories, public-domain text) queryable via list_by_framework"
  - "hardened SC4 allow-list gate: count==106, per-function counts, GOVERN present, planted-withdrawn rejected, de-withdrawal-on-sample"
  - "list_by_framework now resolves either framework OR edition (CSF / CSF 2.0)"
affects:
  - "Plan 01-03 (full 62443 ID skeleton + Rick-authored rubric pours into the same seeds + gate)"
  - "Plan 01-04 (OLIR-bridged + hand-curated crosswalk targets every CSF id against this 106-id list)"
  - "every later phase consumes the full CSF 2.0 catalog query API + the enforced allow-list"
tech-stack:
  added: []
  patterns:
    - "RESEARCH Pitfall 1: de-withdrawal filter on a nested withdraw_reason child (185 -> 106)"
    - "offline build-time fetch vendored as a committed snapshot; runtime never fetches (local-first)"
    - "NIST public-domain CSF text stored verbatim; zero verbatim 62443 text"
key-files:
  created:
    - scripts/build_csf_allowlist.py
    - tests/standards/fixtures/csf_elements_sample.json
  modified:
    - ohm_ai/standards/data/reference/csf_2_0_allowlist.json
    - ohm_ai/standards/data/seeds/nist_csf_2_0.yaml
    - tests/standards/test_allowlist_gate.py
    - ohm_ai/standards/catalog.py
    - .gitignore
decisions:
  - "list_by_framework matches framework OR edition so the plan's own verify command list_by_framework('CSF 2.0') resolves the 106-record catalog without breaking the Plan-01 list_by_framework('CSF') contract (Rule 3 blocking fix; additive, non-breaking)"
  - "Full CSF catalog seed generated programmatically from the verified NIST JSON (function title -> function, category id -> category, category title -> part, subcategory text -> public-domain rubric) to avoid hand-typing the exact 1.1/2.0 errors the allow-list guards against"
  - "Raw ~2MB NIST JSON snapshot kept developer-local + gitignored; only the de-withdrawn 106-id result and a trimmed sample fixture are committed"
metrics:
  duration_minutes: 9
  completed: 2026-06-06
  tasks: 2
  files: 7
  tests: 30
---

# Phase 1 Plan 02: Full CSF 2.0 Catalog + De-Withdrawn 106-ID Allow-List Summary

Poured the full CSF 2.0 breadth onto the Plan-01 skeleton: built the authoritative de-withdrawn 106-ID allow-list from the live NIST CSF JSON (filtering the 79 withdrawn CSF 1.1 phantoms via their nested `withdraw_reason` child), vendored it as a committed snapshot with provenance, authored the full 106-subcategory CSF 2.0 catalog seed (public-domain NIST text), and upgraded the allow-list test to the full-strength SC4 gate — count==106, exact per-function counts, GOVERN present, planted-withdrawn-id rejected, and the de-withdrawal filter exercised against a trimmed JSON sample.

## What Was Built

- **De-withdrawal builder (`scripts/build_csf_allowlist.py`)** — a one-time, developer-run OFFLINE script (never imported by any runtime module). It walks the NIST CSF JSON `function -> category -> subcategory` tree and EXCLUDES any subcategory carrying a `withdraw_reason` child (the 79 withdrawn CSF 1.1 phantoms), yielding exactly **106** clean ids. `--fetch` (once) downloads the raw JSON to a gitignored developer-local file; the default mode reads that file and writes the vendored snapshot; `--self-check` asserts the committed snapshot reconciles to 106 + per-function counts. It also emits a trimmed `csf_elements_sample.json` fixture (one clean `GV.*` + one withdrawn subcategory) for offline tests.
- **Vendored allow-list (`csf_2_0_allowlist.json`)** — replaces the Plan-01 9-id fixture with the real **106 ids** + a `_provenance` object (source URL, fetch date `2026-06`, de-withdrawal method, total + per-function counts, builder reference).
- **Full CSF 2.0 catalog seed (`nist_csf_2_0.yaml`)** — all **106** subcategory records, each with `function` (GOVERN/IDENTIFY/...), `category`, `part` (category label), `control_id`, and the public-domain CSF subcategory text as `rubric` (NIST works are US public-domain). Sourced strictly from the 106-id allow-list; the build gate enforces every catalog CSF id is allowed.
- **Hardened SC4 gate (`test_allowlist_gate.py`)** — now asserts against the REAL allow-list: `len==106`; exact per-function counts GV:31 ID:21 PR:22 DE:11 RS:13 RC:8; GOVERN present; zero `PR.IP-*/PR.PT-*`; planted `ID.GV-01`/`PR.AC-01` rejected by both `gate_csf_ids` and an end-to-end `build()`; the de-withdrawal filter run against `csf_elements_sample.json` drops the withdrawn sub and keeps the clean `GV.*`; and the builder's reconciliation rejects a naive 185-style list.
- **`list_by_framework` edition-aware match (`catalog.py`)** — additive `framework OR edition` match so `list_by_framework("CSF 2.0")` resolves the full 106-record catalog while `list_by_framework("CSF")` still works (and `62443-3-3` etc. unchanged).

## Load-Bearing Correctness Control (verified against live NIST data)

The phase-killer (RESEARCH Pitfall 1 / SC4 / D-10): the NIST endpoint returns **185** subcategory elements, **79** of which are withdrawn CSF 1.1 phantoms (e.g. `ID.GV-01`, `PR.AC-01`) retained in the same tree for crosswalk continuity. Running the de-withdrawal filter against the live endpoint this session reconciled exactly: **185 total -> 79 withdrawn -> 106 clean**, per-function GV:31 ID:21 PR:22 DE:11 RS:13 RC:8, GOVERN present, `ID.GV-01`/`PR.AC-01` correctly in the withdrawn set. The committed allow-list is this 106-id result; the hardened gate fails loudly on a naive 185 list or any planted withdrawn id.

## Verification

- `uv run python scripts/build_csf_allowlist.py --self-check` -> `106 ids, per-function {DE:11, GV:31, ID:21, PR:22, RC:8, RS:13}, GOVERN present, no planted withdrawn id`.
- `uv run ohm-standards build` -> exits 0 (every CSF catalog id passes the 106-id gate).
- `uv run pytest tests/standards -q` -> **30 passed** (up from 24; +6 hardened gate assertions).
- `uv run pytest -q` (whole project) -> **149 passed, 1 skipped** (pre-existing OCR skip, out of scope) — no regression.
- `list_by_framework("CSF 2.0")` -> **106** records; `get_requirement("GV.OC-01").function == "GOVERN"`.
- `grep -rnE "httpx|requests|urllib|socket" ohm_ai/` -> nothing (no runtime network dep; fetch lives only in `scripts/`).
- `uv run ruff check` on all touched modules -> clean.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `list_by_framework("CSF 2.0")` returned 0 against the Plan-01 API**
- **Found during:** Task 2
- **Issue:** The plan's must-have, `key_links`, and `<verify>` command all call `list_by_framework("CSF 2.0")`, but Plan 01 stores `framework: "CSF"` and `edition: "CSF 2.0"` per record — so the literal verify command returned 0, while the existing green `test_catalog.py` asserts `framework == "CSF"`. The two contracts conflict.
- **Fix:** Made `list_by_framework` match `framework OR edition` (additive, non-breaking). `list_by_framework("CSF")` and `list_by_framework("CSF 2.0")` both now resolve the 106-record catalog; `62443-3-3` etc. are unchanged. Touched `catalog.py` (outside the plan's declared `files_modified`) because it is the only place the plan's own acceptance command can be satisfied without breaking the Plan-01 record shape.
- **Files modified:** `ohm_ai/standards/catalog.py`
- **Commit:** 1ebc538

### Scope/sequencing adaptations (not bugs)

- **Catalog seed generated, not hand-typed.** Per RESEARCH "Don't Hand-Roll" (re-typing 106 ids by hand risks the exact 1.1/2.0 errors D-10 guards against), `nist_csf_2_0.yaml` was generated programmatically from the verified NIST JSON, then committed as a diffable seed. Every id is gated against the allow-list at build time.
- **`.gitignore` touched (one line).** Added the developer-local raw NIST snapshot (`scripts/.csf_elements_raw.json`, ~2MB) to `.gitignore` so it is not committed — only the de-withdrawn 106-id result + the trimmed sample fixture are committed. Not in `files_modified`, but a one-line additive gitignore entry needed to keep the 2MB raw feed out of the repo.

### Authentication Gates
None.

## Known Stubs

None. The allow-list is the real de-withdrawn 106; the catalog seed carries real public-domain NIST CSF text for all 106 subcategories; the gate is at full strength (not always-pass). The remaining Phase-1 breadth (full 62443 ID skeleton + Rick-authored rubric in 01-03; bridged/curated crosswalk in 01-04) is scheduled, not stubbed here. The 62443 fixture rubric still carries `PLACEHOLDER` text by design (D-02 — Rick authors in 01-03); that is the copyright-safe posture, untouched by this plan.

## Threat Flags

None — no new security surface beyond the plan's `<threat_model>`. The fetch lives only under `scripts/` (no network import under `ohm_ai/`); the allow-list ships as a committed snapshot (local-first preserved); the builder self-checks count==106 + per-function counts so a malformed/changed feed fails loudly (T-02-01); the de-withdrawal filter + hardened gate are the T-02-02 phase-killer guard.

## Self-Check: PASSED

- Created files exist: `scripts/build_csf_allowlist.py`, `tests/standards/fixtures/csf_elements_sample.json`.
- Modified files exist: `ohm_ai/standards/data/reference/csf_2_0_allowlist.json` (106 ids), `ohm_ai/standards/data/seeds/nist_csf_2_0.yaml` (106 records), `tests/standards/test_allowlist_gate.py` (hardened), `ohm_ai/standards/catalog.py`.
- Both per-task commits present: `800f635` (allow-list builder + 106-id snapshot + sample fixture), `1ebc538` (full catalog seed + hardened gate + edition-aware list_by_framework).
