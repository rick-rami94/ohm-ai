---
phase: 02-evidence-pipeline
plan: 03
subsystem: evidence-parsing
tags: [firewall, acl, ciscoconfparse2, ios, asa, junos, fortigate, fail-loud, evid-04]

# Dependency graph
requires:
  - phase: 02-01
    provides: "EvidenceItem/FirewallRuleIR/Provenance/SourceSpan model, register_parser registry seam, UnknownDialectError, EvidenceStore"
provides:
  - "firewall_config parser self-registered via register_parser (detect -> adapter -> ordered FirewallRuleIR + synthesized implicit-deny)"
  - "Cisco IOS + ASA + Junos brace adapters preserving rule_index in source order"
  - "Fail-loud UnknownDialectError on FortiGate and any unknown/garbage dialect (never partial-parse)"
  - "Golden IOS IR fixture + fail-loud negative test fixtures for downstream slices to model against"
affects: [02-evidence-pipeline wave-1 slices, phase-4-segmentation-analysis, phase-4-citations]

# Tech tracking
tech-stack:
  added: []  # ciscoconfparse2 already in the stack (02-01 / CLAUDE.md); no new deps
  patterns:
    - "Vendor-detect -> dialect-adapter -> IR -> synthesized terminal implicit-deny (02-RESEARCH Pattern 2)"
    - "Detected-but-unsupported dialect (fortigate) raises rather than returning a partial/empty result"
    - "Adapter ADAPTERS map keyed on detected vendor; missing key = loud failure, not silent skip"

key-files:
  created:
    - ohm_ai/evidence/parsers/__init__.py
    - ohm_ai/evidence/parsers/firewall/__init__.py
    - ohm_ai/evidence/parsers/firewall/detect.py
    - ohm_ai/evidence/parsers/firewall/ios.py
    - ohm_ai/evidence/parsers/firewall/junos.py
    - ohm_ai/evidence/parsers/firewall/ir.py
    - tests/evidence/test_firewall.py
    - tests/evidence/fixtures/firewall/ios_acl.txt
    - tests/evidence/fixtures/firewall/asa_acl.txt
    - tests/evidence/fixtures/firewall/junos.conf
    - tests/evidence/fixtures/firewall/fortigate.conf
    - tests/evidence/fixtures/firewall/garbage.txt
    - tests/evidence/fixtures/firewall/expected_ios.json
  modified: []

key-decisions:
  - "Check `ip access-list` (IOS) signature BEFORE the generic `access-list ... extended` (ASA) signature, because `access-list` is a substring of `ip access-list` and would otherwise mis-detect IOS as ASA"
  - "FortiGate signature is recognized in detect_vendor (returns 'fortigate') but has NO adapter in the ADAPTERS map, so dispatch raises UnknownDialectError — detected-but-unsupported is a deliberate, testable fail-loud path distinct from undetected garbage"
  - "Terminal implicit-deny is synthesized once in ir.build_rules (shared across all dialects), not per-adapter, so every dialect gets an identical is_implicit=True deny-all terminal with raw_text='<implicit deny-all>'"
  - "ACE tokenization is positional/deterministic (no regex guessing): <action> <protocol> <src-spec> [port-op] <dst-spec> [port-op]; specs are any | host <ip> | <ip> <mask/wildcard>"
  - "EvidenceItem ids are content-addressed (sha256 of engagement:file:rule_index:raw_text) so re-ingest is idempotent per rule"

patterns-established:
  - "Pattern: self-registering parser slice — importing ohm_ai.evidence.parsers.firewall triggers register_parser('firewall_config', parse_firewall) at import time; no edits to registry.py/ingest.py"
  - "Pattern: golden IR round-trip — parse output model_dump_json compared payload-for-payload against a checked-in expected_*.json fixture"

requirements-completed: [EVID-04]

# Metrics
duration: ~20min
completed: 2026-06-05
---

# Phase 2 Plan 03: Firewall/ACL Parser (EVID-04) Summary

**Deterministic vendor-aware firewall parsing: Cisco IOS/ASA and Junos brace configs parse into an ordered, vendor-agnostic FirewallRuleIR with a synthesized explicit implicit-deny; FortiGate and any unknown dialect fail loud with UnknownDialectError instead of partial-parsing.**

## Performance

- **Duration:** ~20 min
- **Tasks:** 1/1 (TDD vertical slice)
- **Files created:** 13
- **Files modified:** 0 (frozen 02-01 contract consumed, never edited)
- **Tests:** 15 firewall tests + 48 total suite, all green

## Accomplishments
- Implemented the phase's hardest fail-loud logic: `detect_vendor` -> dialect adapter -> ordered `FirewallRuleIR` -> synthesized terminal implicit-deny, with `UnknownDialectError` on unsupported/unknown dialects.
- Cisco IOS and ASA ACLs parse via `ciscoconfparse2.CiscoConfParse` (IOS syntax) into contiguous `rule_index` order with action/protocol/src/dst/ports populated and verbatim `raw_text`.
- Junos brace-delimited security policies parse via `CiscoConfParse(..., syntax='junos')`, carrying `src_zone`/`dst_zone` from the `from-zone X to-zone Y` block and the action from each policy's `then { ... }` clause.
- FortiGate (detected but unsupported in v1) and garbage (no signature) both raise `UnknownDialectError` — asserted as the exact exception type, never an empty-list fallback.
- Parser self-registers as `firewall_config` via `register_parser`; no edits to `registry.py`, `model.py`, `ingest.py`, or any 02-01 core module.

## Task Commits

Each task was committed atomically:

1. **Task 1: Vendor detection + fail-loud dispatch + IOS/ASA + Junos adapters + implicit-deny synthesis** - `6c4f149` (feat)

_TDD note: this single-task vertical slice (fixtures + tests + implementation) was developed test-first (RED via probe runs against fixtures, then GREEN implementation) and committed as one cohesive feat commit since the tests and implementation are inseparable for this slice._

## Files Created/Modified
- `ohm_ai/evidence/parsers/__init__.py` - parsers package marker
- `ohm_ai/evidence/parsers/firewall/__init__.py` - package; importing it self-registers the parser
- `ohm_ai/evidence/parsers/firewall/detect.py` - `detect_vendor`: signature-based vendor detection, raises `UnknownDialectError` on unknown
- `ohm_ai/evidence/parsers/firewall/ios.py` - `parse_ios`/`parse_asa`: Cisco ACE -> ordered `FirewallRuleIR` via ciscoconfparse2 + positional ACE tokenizer
- `ohm_ai/evidence/parsers/firewall/junos.py` - `parse_junos`: brace-dialect policies via `syntax='junos'`, zone-aware
- `ohm_ai/evidence/parsers/firewall/ir.py` - `build_rules` (detect->dispatch->implicit-deny) + `parse_firewall` registry entrypoint (stamps EvidenceItem + Provenance); `register_parser("firewall_config", parse_firewall)`
- `tests/evidence/test_firewall.py` - 15 tests: golden IOS round-trip, contiguous rule_index, implicit-deny terminal (IOS/ASA/Junos), ASA/Junos detect+parse, FortiGate+garbage fail-loud, self-registration, entrypoint provenance
- `tests/evidence/fixtures/firewall/*.txt|*.conf|*.json` - IOS/ASA/Junos/FortiGate/garbage fixtures + golden `expected_ios.json`

## Verification
- `uv run pytest tests/evidence/test_firewall.py -x -q` -> 15 passed
- `uv run pytest tests/ -q` -> 48 passed (no regression from the import-time self-registration side effect)
- `uv run ruff check ohm_ai/evidence/parsers/firewall` -> clean
- `uv run ruff format --check` -> clean (junos.py auto-formatted)
- Acceptance greps: `grep -q "syntax" junos.py` OK; `grep -q 'register_parser("firewall_config"' ir.py` OK
- Frozen files unmodified: `git status --short` empty for model.py/registry.py/errors.py/store.py; STATE.md/ROADMAP.md untouched

## Deviations from Plan

**1. [Rule 1 - Bug] Detection ordering: IOS before ASA**
- **Found during:** Task 1 (first dry-run against fixtures)
- **Issue:** Initial `detect.py` checked the ASA `access-list ... extended` signature before the IOS `ip access-list` signature. Because `access-list` is a substring of `ip access-list` and the IOS fixture uses `ip access-list extended ...`, the IOS config was mis-detected as `cisco-asa` and parse_asa returned no rules (only the implicit-deny). This is exactly the silent-mis-parse class the plan exists to prevent.
- **Fix:** Reordered detection so `ip access-list` (IOS) is checked before the generic `access-list`/`object network` (ASA) signatures.
- **Files modified:** `ohm_ai/evidence/parsers/firewall/detect.py`
- **Commit:** `6c4f149` (folded into the slice commit)

**2. [Rule 2 - Missing critical functionality] FortiGate vs Junos `set`-style disambiguation**
- **Found during:** Task 1
- **Issue:** The 02-RESEARCH reference signature `"\nset " in head -> junos-set` could collide with FortiGate, which also uses `set`. A FortiGate config could be mis-routed.
- **Fix:** FortiGate detection requires a FortiGate-specific marker (`config firewall`, a `next` line, or a trailing `end`) in addition to `set`, so FortiGate is unambiguously detected and routed to the (intentionally absent) adapter -> `UnknownDialectError`. v1 supports the Junos *brace* dialect only (per plan scope), so a pure Junos `set`-style path is not claimed.
- **Files modified:** `ohm_ai/evidence/parsers/firewall/detect.py`
- **Commit:** `6c4f149`

## Threat Model Compliance
- **T-02-03-01 (Tampering / FortiGate silent mis-parse):** mitigated — `detect_vendor` runs first; FortiGate is detected and routed to a missing adapter -> `UnknownDialectError`; asserted by `test_fail_loud` + `test_fortigate_is_detected_but_unsupported`.
- **T-02-03-02 (Repudiation / dropped order or implicit-deny):** mitigated — `rule_index` contiguous in source order (asserted for IOS/ASA/Junos) + single synthesized `is_implicit=True` terminal (asserted) + golden IOS round-trip.
- **T-02-03-03 (DoS / large config):** detection reads only the first 4000 chars (`_HEAD_CHARS`); size cap remains at ingest (02-01).
- **T-02-03-04 (Info disclosure / logging raw config):** no raw config is logged in this slice; `raw_text` lives only in the persisted IR, consistent with the 02-01 logging rule.

## Known Stubs
None. The Junos `set`-style and FortiGate adapters are intentionally absent per plan scope (v1 = IOS/ASA/Junos-brace); both unknown and detected-but-unsupported dialects fail loud by design rather than via a stub.

## Self-Check: PASSED
- All 13 created files exist on disk (verified below).
- Task commit `6c4f149` exists in git log.
- No modifications to STATE.md / ROADMAP.md / frozen 02-01 modules.
