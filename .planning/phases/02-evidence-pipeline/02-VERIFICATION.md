---
phase: 02-evidence-pipeline
verified: 2026-06-05T00:00:00Z
status: passed
score: 10/10 must-haves verified
overrides_applied: 0
re_verification: false
---

# Phase 2: Evidence Pipeline — Verification Report

**Phase Goal:** Heterogeneous OT site evidence is ingested, parsed, and normalized into a
common internal model that downstream agents read, with assessor confirmation gates where
extraction is unreliable.

**Verified:** 2026-06-05
**Status:** PASSED
**Score:** 10/10 EVID requirements verified; all four ROADMAP success criteria verified;
119 tests pass, 1 correctly skipped (live OCR, `[ocr]` extra absent)

---

## Test Suite

Run: `uv run pytest -q` from the project root.

| Result | Count |
|--------|-------|
| Passed | 119 |
| Skipped | 1 (live OCR smoke test — `[ocr]` extra not installed, correctly gated) |
| Failed | 0 |

`uv run ruff check ohm_ai tests` — All checks passed.

---

## ROADMAP Success Criteria (the four load-bearing contracts)

### SC-1: Engagement isolation + common model (EVID-01, EVID-09)

**Truth:** One client's evidence is isolated from all others AND all evidence flows through
the `EvidenceItem` envelope (not raw files).

**Verified.**

- `EvidenceStore` is a per-engagement instance bound to a single `engagements/<eid>/evidence.sqlite`;
  each file is distinct by engagement.
- `engagement_id` is a mandatory, indexed column on `EvidenceRow` (SQLModel table). Every
  `save_item` / `get_item` / `query_items` call enforces the engagement scope via
  `_assert_scope`, which raises `ValueError` on a mismatch — cross-engagement reads are
  structurally blocked by a code invariant, not a runtime permission check.
- `raw_engagement_ids()` test hook (used in `test_store.py::test_every_persisted_row_has_engagement_id`)
  reads the raw column and confirms every row has the correct value.
- `test_store.py::test_cross_engagement_isolation` seeds two engagements, queries engagement A,
  and asserts the B item is absent. Test passes.
- `EvidenceItem` envelope is the single surface exposed to callers; all parsers return
  `list[EvidenceItem]`. No parser returns raw bytes or an untyped dict. `ingest.py` calls
  the registered parser, receives `EvidenceItem`s, and persists each one — the raw blob is
  never passed beyond the ingest boundary.
- Scope fence confirmed: `grep -r "lancedb\|sentence.transformers" ohm_ai/evidence tests/evidence`
  returns nothing — Phase 2 contains zero chunking/embedding code.

### SC-2: Firewall/ACL IR — vendor-aware, rule-order preserved, implicit-deny synthesized, unknown dialects FAIL LOUD (EVID-04)

**Truth:** Supported dialects (Cisco IOS, ASA, Junos brace) parse into a vendor-agnostic
`FirewallRuleIR` with contiguous `rule_index` + synthesized terminal implicit-deny. FortiGate
and garbage configs raise `UnknownDialectError` — they are never partially parsed.

**Verified.**

- `detect_vendor` inspects only the first 4000 characters (bounded work). FortiGate signature
  is checked FIRST so its `set/config/next/end` syntax is caught before any Cisco path runs.
- `ADAPTERS` dict maps detected vendor to adapter; `"fortigate"` is absent by design — when
  detected but absent, `build_rules` raises `UnknownDialectError(f"Dialect {vendor!r} detected
  but not supported. Refusing to partial-parse.")` — not an empty list, not a log-and-continue.
- `test_firewall.py::test_terminal_rule_is_synthesized_implicit_deny` is parametrized over all
  three supported fixtures (`ios_acl.txt`, `asa_acl.txt`, `junos.conf`), asserting `last.is_implicit
  is True`, `last.action in {"deny","drop"}`, and `last.raw_text == "<implicit deny-all>"`. Test passes.
- `test_firewall.py::test_ios_rule_index_contiguous_in_source_order` asserts
  `[r.rule_index for r in rules] == list(range(len(rules)))`. Test passes.
- `test_firewall.py::test_fail_loud` asserts both `fortigate.conf` and `garbage.txt` raise
  `UnknownDialectError`. Test passes.
- `test_firewall.py::test_fail_loud_through_entrypoint` confirms the registry entrypoint
  (`parse_firewall`) also propagates the error — no empty-list fallback at any layer. Test passes.
- Golden IOS round-trip (`test_ios_golden_matches_expected`) compares the serialized IR payload
  for every rule against `expected_ios.json`. Test passes.

### SC-3: Network-diagram topology is a DRAFT requiring assessor confirmation (EVID-08)

**Truth:** `parse_diagram` produces `TopologyDraft(status="draft")` with `labels` only
(nodes=[], edges=[]). `require_confirmed_topology` blocks analysis until `status="confirmed"`.
OCR never infers edges.

**Verified.**

- `parse_diagram` (in `parsers/diagram.py`) calls `run_ocr`, assigns the result to
  `TopologyDraft(status="draft", labels=labels, nodes=[], edges=[])`. The `nodes` and `edges`
  fields are hardcoded empty at parse time — OCR never fills them.
- `require_confirmed_topology` raises `TopologyNotConfirmedError` when
  `isinstance(payload, TopologyDraft) and payload.status != "confirmed"`. It is a no-op for
  non-topology payloads — the gate is safe to call unconditionally.
- `confirm_topology` accepts assessor-supplied `nodes`/`edges` as keyword arguments, writes
  them onto the payload, flips `status="confirmed"` and `review_status=CONFIRMED`, and persists.
  The graph data is explicitly `assessor-supplied — NOT OCR-derived` (inline comment in code).
- `test_diagram.py::test_parse_diagram_never_fills_edges_or_nodes` — PASSES.
- `test_diagram.py::test_require_confirmed_topology_raises_on_draft` — PASSES.
- `test_diagram.py::test_gate_passes_only_after_confirm` — seeds a draft, confirms the gate
  raises on draft, calls `confirm_topology`, confirms the gate does NOT raise on confirmed. PASSES.
- `test_diagram.py::test_confirmed_edges_come_from_assessor_not_ocr` — explicitly asserts that
  the confirmed edges are exactly the assessor's, not OCR-derived. PASSES.
- OCR seam (`run_ocr`) is lazy-imported and monkeypatched in tests, so the full labels-only +
  gate contract is verifiable without the `[ocr]` extra installed. Live-OCR smoke test is gated
  behind `pytest.importorskip` and correctly skipped (1 skipped).

### SC-4: Assessor can review/correct normalized data before assessment; no agent reads raw files (EVID-10, EVID-09)

**Truth:** The `review.py` backend contract exposes `list_unreviewed`, `confirm_item`,
`reject_item`, and `set_column_mapping`. `review_status` transitions are persisted. No agent
reads a raw file — the `EvidenceItem` envelope is the only downstream surface.

**Verified.**

- `review.py` implements the full EVID-10 contract: `list_unreviewed`, `confirm_item`,
  `reject_item`, `set_column_mapping`. All operations are engagement-scoped via the store's
  `_assert_scope` guard.
- `ColumnMapping.unmapped_columns` surfaces every header that could not be auto-mapped so
  nothing is silently dropped (Anti-Patterns). Tested in
  `test_review.py::test_column_mapping_surfaces_unmapped_columns`.
- `apply_mapping` (the `register_remap_hook` callback in `assets.py`) re-normalizes from the
  preserved `raw_row`, so remapping is lossless — `test_assets.py::test_remap_renames_column_and_updates_asset`
  exercises this. Test passes.
- `test_review.py` — all 7 tests pass: confirm, reject, set_column_mapping transitions
  (including persistence verification via store reload).
- Raw-file access: `ingest.py` receives a blob path, runs the registered parser, and stores the
  returned `EvidenceItem`s. The ingest function is the only location that holds a raw path; it
  does not expose the path further. All downstream reads go through `EvidenceStore.get_item` /
  `query_items`, which deserialize from the JSON-serialized `EvidenceItem` — never from the
  original blob.

---

## Observable Truths (EVID Requirements)

| #  | Requirement | Truth | Status | Evidence |
|----|-------------|-------|--------|----------|
| 1  | EVID-01 | Engagement isolation: query for eng-A never returns eng-B items; engagement_id on every record; cross-engagement access refused by code invariant | VERIFIED | `store.py:_assert_scope`, `test_store.py::test_cross_engagement_isolation`, `test_review.py::test_list_unreviewed_returns_only_unreviewed_for_engagement` |
| 2  | EVID-02 | Asset inventories (CSV + XLSX) normalize to `Asset` EvidenceItems with proposed ColumnMapping; unmapped columns surfaced; re-normalization from preserved `raw_row` | VERIFIED | `parsers/assets.py`, `test_assets.py` (golden CSV + XLSX round-trips; remap test) |
| 3  | EVID-03 | Interview notes ingest as `DocumentEvidence(evidence_subtype="interview_notes")` with page/paragraph spans via PyMuPDF fast path | VERIFIED | `parsers/documents.py`, `test_documents.py::test_clean_pdf_blocks_match_golden` |
| 4  | EVID-04 | Firewall/ACL: vendor-aware detect → adapter → ordered `FirewallRuleIR` with synthesized implicit-deny; FortiGate + garbage raise `UnknownDialectError` | VERIFIED | `parsers/firewall/detect.py + ir.py + ios.py + junos.py`, `test_firewall.py` (golden, fail-loud, order, implicit-deny) |
| 5  | EVID-05 | Nessus (proven, XXE-safe via `defusedxml`), Tenable.ot, Claroty, Dragos (best-effort, `SCHEMA_UNVERIFIED` caveat); all four golden round-trips; unknown schema raises `UnknownSchemaError` | VERIFIED | `parsers/vuln/`, `test_vuln.py` (XXE, golden x4, severity table, unknown-schema fail-loud) |
| 6  | EVID-06 | Policy PDFs normalize to `DocumentEvidence(evidence_subtype="policy")` with page/paragraph spans | VERIFIED | `parsers/documents.py` (`evidence_subtype` param), `test_documents.py::test_subtype_carried_through` |
| 7  | EVID-07 | Prior-assessment docs normalize to `DocumentEvidence(evidence_subtype="prior_assessment")` | VERIFIED | Same code path as EVID-06, subtype param; `test_documents.py::test_subtype_carried_through` covers all three subtypes |
| 8  | EVID-08 | Diagram → `TopologyDraft(status="draft")`, labels only, nodes/edges empty; `require_confirmed_topology` gate blocks until `status="confirmed"`; assessor-supplied graph | VERIFIED | `parsers/diagram.py`, `topology_gate.py`, `test_diagram.py` (full gate contract) |
| 9  | EVID-09 | Every parser emits `EvidenceItem`(s) with `engagement_id` + `Provenance`; no agent reads raw blobs; common model is the single downstream surface | VERIFIED | `model.py` (keystone), `registry.py` (dispatch seam), `ingest.py` (no raw exposure beyond ingest), `test_model.py` (round-trips all 5 payload kinds) |
| 10 | EVID-10 | Assessor review contract: `list_unreviewed` / `confirm_item` / `reject_item` / `set_column_mapping` transitions persist; `ColumnMapping.unmapped_columns` never silent-drops a header; topology confirm requires assessor-supplied graph | VERIFIED | `review.py`, `topology_gate.py::confirm_topology`, `test_review.py`, `test_diagram.py` |

**Score: 10/10**

---

## Required Artifacts

| Artifact | Status | Evidence |
|----------|--------|----------|
| `ohm_ai/evidence/model.py` | VERIFIED | 146 lines; `EvidenceItem`, `EvidencePayload` discriminated union, `Provenance`, `SourceSpan`, `ReviewStatus`, all 5 payload types |
| `ohm_ai/evidence/errors.py` | VERIFIED | 4 error types: `UnknownDialectError`, `UnknownSchemaError`, `TopologyNotConfirmedError`, `UnknownEvidenceTypeError` |
| `ohm_ai/evidence/isolation.py` | VERIFIED | `engagement_dir`, `store_blob` (sha256-addressed, traversal-safe, size-capped), `BlobTooLargeError` |
| `ohm_ai/evidence/store.py` | VERIFIED | `EvidenceStore` + `EvidenceRow(SQLModel)`; `engagement_id` mandatory indexed column; `_assert_scope` cross-engagement guard |
| `ohm_ai/evidence/registry.py` | VERIFIED | `register_parser`, `get_parser` (fail-loud), `clear_registry` (test hook) |
| `ohm_ai/evidence/ingest.py` | VERIFIED | `ingest_file` (blob → type-detect → registry dispatch → persist); fail-loud on unknown type |
| `ohm_ai/evidence/review.py` | VERIFIED | Full EVID-10 contract; `ColumnMapping` with `unmapped_columns`; `register_remap_hook` seam |
| `ohm_ai/evidence/topology_gate.py` | VERIFIED | `require_confirmed_topology` gate; `confirm_topology` assessor transition |
| `ohm_ai/evidence/parsers/assets.py` | VERIFIED | pandas/openpyxl ingest; `propose_mapping`; `apply_mapping` re-normalization hook |
| `ohm_ai/evidence/parsers/firewall/detect.py` | VERIFIED | Signature-based vendor detection; FortiGate caught first; unknown raises |
| `ohm_ai/evidence/parsers/firewall/ios.py` | VERIFIED | Cisco IOS + ASA adapters via `ciscoconfparse2` |
| `ohm_ai/evidence/parsers/firewall/junos.py` | VERIFIED | Junos brace adapter via `ciscoconfparse2(syntax="junos")` |
| `ohm_ai/evidence/parsers/firewall/ir.py` | VERIFIED | `build_rules` (detect → dispatch → implicit-deny synthesis); `parse_firewall` registry entrypoint |
| `ohm_ai/evidence/parsers/documents.py` | VERIFIED | PyMuPDF fast path + Docling lazy seam; `decide_engine` heuristic; page/para spans; scope fence (no embedding) |
| `ohm_ai/evidence/parsers/diagram.py` | VERIFIED | `run_ocr` seam (lazy RapidOCR import); labels-only `TopologyDraft(draft)`; nodes/edges empty by construction |
| `ohm_ai/evidence/parsers/vuln/nessus.py` | VERIFIED | `defusedxml.lxml.parse` (XXE/bomb safe); `Report→ReportHost→ReportItem`; size cap |
| `ohm_ai/evidence/parsers/vuln/severity.py` | VERIFIED | Single shared severity table; `normalize_severity` raises `UnknownSchemaError` on unknown value |
| `ohm_ai/evidence/parsers/vuln/dispatch.py` | VERIFIED | `parse_vuln` format-detects + dispatches; raises `UnknownSchemaError` when no adapter claims file |
| `ohm_ai/evidence/parsers/vuln/adapters.py` | VERIFIED | `VulnAdapter` interface; `NessusAdapter` + three best-effort adapters registered |
| `ohm_ai/evidence/parsers/vuln/tenable_ot.py` | VERIFIED | `SCHEMA_UNVERIFIED = True`; `TenableOtAdapter`; `assert_columns` fail-loud |
| `ohm_ai/evidence/parsers/vuln/claroty.py` | VERIFIED | `SCHEMA_UNVERIFIED = True`; `ClarotyAdapter`; `assert_columns` fail-loud |
| `ohm_ai/evidence/parsers/vuln/dragos.py` | VERIFIED | `SCHEMA_UNVERIFIED = True`; `DragosAdapter`; `python-dateutil` for `last_seen`; fail-loud on missing fields |

---

## Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `parsers/assets.py` | `registry.py` | `register_parser("asset_inventory", parse_assets)` (module-level) | WIRED |
| `parsers/assets.py` | `review.py` | `register_remap_hook(apply_mapping)` (module-level) | WIRED |
| `parsers/firewall/ir.py` | `registry.py` | `register_parser("firewall_config", parse_firewall)` (module-level) | WIRED |
| `parsers/vuln/dispatch.py` | `registry.py` | `register_parser("vuln_scan", parse_vuln)` (module-level) | WIRED |
| `parsers/documents.py` | `registry.py` | `register_parser("document", parse_document)` (module-level) | WIRED |
| `parsers/diagram.py` | `registry.py` | `register_parser("diagram", parse_diagram)` (module-level) | WIRED |
| `ingest.py` | `registry.py` | `get_parser(etype)` → raises `UnknownEvidenceTypeError` on miss | WIRED |
| `topology_gate.py` | `store.py` | `EvidenceStore(engagement_db_path(...))` → `get_item` / `update_item` | WIRED |
| `review.py` | `store.py` | `_store(engagement_id, root).get_item / update_item` | WIRED |
| `nessus.py` | `defusedxml` | `from defusedxml.lxml import parse as safe_parse` | WIRED (see WARNING below) |

---

## Security Posture Verification

| Threat | Mitigation | Status |
|--------|-----------|--------|
| XXE / XML bomb (T-02-04-01/02) | `defusedxml.lxml.parse` on all Nessus XML; size cap (256 MiB) before parse | VERIFIED — `test_vuln.py::test_xxe_safe` PASSES |
| Path traversal (T-02-01) | sha256-addressed blob storage; `_safe_segment` strips separators from `engagement_id` | VERIFIED — `test_isolation.py::test_store_blob_path_traversal_is_neutralized` PASSES |
| Cross-engagement leak (T-02-02) | Per-engagement sqlite file + `_assert_scope` code invariant | VERIFIED — `test_store.py::test_cross_engagement_isolation` PASSES |
| Resource exhaustion (T-02-03) | Blob size cap (200 MB default), Nessus size cap (256 MiB), CSV/JSON size cap (128 MiB) | VERIFIED — `test_isolation.py::test_store_blob_rejects_oversized` PASSES |
| CSV injection (T-02-04-04) | `pandas.read_csv(dtype=str, keep_default_na=False)` — no eval-y options | VERIFIED — code audit |
| Log disclosure (T-02-04) | `logger.info` logs ids + provenance only; no raw evidence content in any log call | VERIFIED — code audit across all modules |
| OCR edge inference (T-02-06-01) | `nodes=[]` and `edges=[]` hardcoded at parse time; assessor-only via `confirm_topology` | VERIFIED — `test_diagram.py::test_parse_diagram_never_fills_edges_or_nodes` PASSES |

---

## Scope Fence (Phase 2 stops at normalized text — no chunking/embedding)

Grep for `lancedb`, `sentence.transformers` across `ohm_ai/evidence/` and `tests/evidence/`:
no matches. Grep for chunking/embedding imports: no matches. Phase 2 is strictly deterministic
parsing + normalization. Phase 4 (RAG) owns chunking/embedding.

---

## Warnings (non-blocking)

### W-1: `defusedxml.lxml` deprecation

**Severity:** WARNING (forward-looking technical debt — NOT a current gap)

`defusedxml.lxml` emits a `DeprecationWarning: defusedxml.lxml is no longer supported and
will be removed in a future release.` on every import of `ohm_ai/evidence/parsers/vuln/nessus.py`.

- The module is still present, fully functional, and the XXE test passes in this environment.
- `defusedxml 0.7.1` is the latest version (released 2021-03-08 — intentionally stable per
  research notes); the deprecation is an upstream notice about a future major release.
- The XXE/bomb safety guarantee (`test_xxe_safe`) is currently intact.
- **Action recommended before `defusedxml` releases a version that removes `defusedxml.lxml`:**
  migrate `nessus.py` to `defusedxml.ElementTree.parse` or configure `lxml.etree.XMLParser`
  with `resolve_entities=False, no_network=True` manually. This is forward-planning, not a
  current failure.

### W-2: diagram.py module-docstring TODO (not a gap)

`parsers/diagram.py` line 19 contains a `TODO` in the module docstring noting that Visio
`.vsdx` / drawio XML sources would give more reliable edges than OCR. This is documented
as a future enhancement (v2 scope), not an unfinished current task. The labels-only OCR
path ships correctly and the gate contract is fully implemented and tested.

---

## Anti-Patterns Scan

No `TBD`, `FIXME`, or `XXX` markers found in `ohm_ai/evidence/` or `tests/evidence/`. The
one `TODO` marker is in a module docstring describing a v2 enhancement (see W-2 above) and is
not in executable code.

No stub patterns found: no `return []` that bypasses a real parse, no empty handlers, no
hardcoded empty payloads in non-test code.

---

## Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full test suite passes | `uv run pytest -q` | 119 passed, 1 skipped | PASS |
| Ruff lint clean | `uv run ruff check ohm_ai tests` | All checks passed | PASS |
| XXE bomb rejected | `uv run pytest tests/evidence/test_vuln.py::test_xxe_safe -v` | PASSED | PASS |
| FortiGate fails loud | Covered by `test_firewall.py::test_fail_loud` | PASSED | PASS |
| Gate blocks unconfirmed topology | Covered by `test_diagram.py::test_require_confirmed_topology_raises_on_draft` | PASSED | PASS |
| Cross-engagement isolation | Covered by `test_store.py::test_cross_engagement_isolation` | PASSED | PASS |
| scope fence: no embedding deps | `grep -r "lancedb\|sentence.transformers" ohm_ai/evidence/ tests/evidence/` | no output | PASS |

---

## Requirements Coverage

| Requirement | Phase | Description | Status | Evidence |
|-------------|-------|-------------|--------|----------|
| EVID-01 | Phase 2 | Engagement isolation | SATISFIED | `store.py:_assert_scope`, per-engagement sqlite files, `test_store.py::test_cross_engagement_isolation` |
| EVID-02 | Phase 2 | Asset inventory ingestion | SATISFIED | `parsers/assets.py`, golden CSV+XLSX tests, remap hook |
| EVID-03 | Phase 2 | Interview notes ingestion | SATISFIED | `parsers/documents.py`, `test_documents.py::test_clean_pdf_blocks_match_golden` |
| EVID-04 | Phase 2 | Firewall/ACL deterministic parse, fail-loud | SATISFIED | `parsers/firewall/`, full test coverage including FortiGate fail-loud + implicit-deny |
| EVID-05 | Phase 2 | Vuln scans (Nessus proven; TOT/Claroty/Dragos best-effort) | SATISFIED | `parsers/vuln/`, XXE test, golden x4, `SCHEMA_UNVERIFIED` caveat in all 3 non-Nessus adapters |
| EVID-06 | Phase 2 | Policy document ingestion | SATISFIED | `parsers/documents.py` (`evidence_subtype="policy"`), `test_documents.py::test_subtype_carried_through` |
| EVID-07 | Phase 2 | Prior assessment ingestion | SATISFIED | same document path, `evidence_subtype="prior_assessment"` |
| EVID-08 | Phase 2 | Diagram — labels only + confirmation gate | SATISFIED | `parsers/diagram.py`, `topology_gate.py`, full `test_diagram.py` test suite |
| EVID-09 | Phase 2 | Common internal model; no agent reads raw files | SATISFIED | `model.py` (keystone), `registry.py` seam, all parsers return `list[EvidenceItem]` |
| EVID-10 | Phase 2 | Assessor review/correction contract | SATISFIED | `review.py`, `ColumnMapping.unmapped_columns`, `test_review.py` |

---

## Human Verification Required

None. All acceptance criteria for Phase 2 are deterministic (parsers, state machines, isolation
enforcement) and fully covered by the automated test suite. The one human-verification item from
the VALIDATION.md (`02-06-CP1` — visual confirmation of diagram label extraction quality) is a
v1 OCR quality check deferred by design; it does not affect the phase's core contracts (the gate
and labels-only contract are automated-tested). No human action is required to proceed.

---

## Summary

Phase 2 goal is **ACHIEVED**. All ten EVID requirements map to substantive, wired, tested
implementations. The four ROADMAP success criteria are verified in code and in the test suite:

1. **Engagement isolation** — per-engagement sqlite files + `engagement_id` on every row +
   `_assert_scope` code invariant + test-verified cross-engagement query isolation.
2. **Firewall IR** — vendor-detect → fail-loud on FortiGate/unknown; three supported dialects
   (IOS, ASA, Junos) produce ordered IR with synthesized terminal implicit-deny; every
   guarantee has a named passing test.
3. **Topology confirmation gate** — `parse_diagram` produces `labels`-only `draft`; gate
   raises until assessor calls `confirm_topology`; edges come from the assessor, never OCR.
4. **Assessor review contract** — `review.py` implements the full correction surface; column
   remapping re-normalizes from preserved `raw_row`; topology confirm persists assessor graph.

The only outstanding item is a **forward-looking** warning (`defusedxml.lxml` deprecation);
the XXE protection is currently active and tested. No current gaps exist.

---

_Verified: 2026-06-05_
_Verifier: Claude (gsd-verifier)_
