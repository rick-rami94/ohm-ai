---
phase: 2
slug: evidence-pipeline
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-06-05
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x (+ pytest-asyncio) |
| **Config file** | none yet — Wave 0 installs (`pyproject.toml` / `pytest.ini`) |
| **Quick run command** | `uv run pytest -q` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~30 seconds (deterministic parsers; no model inference in Phase 2) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest -q`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

> One row per task across all 6 plans. Every EVID requirement maps to a deterministic
> golden-fixture test (input file → expected normalized model) plus a fail-loud assertion
> where the requirement demands it (EVID-04 unknown dialect, EVID-05 unknown schema/XXE,
> EVID-08 unconfirmed-topology block). Wave 0 (plan 02-01) builds the test infra + frozen
> contract; all Wave 1 slices test against it.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-T1 | 01 | 0 | EVID-01, EVID-09, EVID-10 | T-02-SC | uv installs pinned/slopchecked deps; no embedding deps; test infra + fixtures dir scaffolded | unit/infra | `uv run python -c "import ohm_ai, ohm_ai.evidence" && uv run pytest -q && uv run ruff check ohm_ai tests` | ❌ W0 | ⬜ pending |
| 02-01-T2 | 01 | 0 | EVID-09, EVID-01 | T-02-01, T-02-03 | EvidenceItem round-trips; engagement_id + provenance enforced; sha256-addressed traversal-safe blob storage | unit | `uv run pytest tests/evidence/test_model.py tests/evidence/test_isolation.py -x -q && uv run ruff check ohm_ai/evidence` | ❌ W0 | ⬜ pending |
| 02-01-T3 | 01 | 0 | EVID-01, EVID-10 | T-02-02, T-02-04, T-02-05 | cross-engagement isolation; fail-loud unknown evidence_type; review_status transitions; ids/provenance logged only | unit | `uv run pytest tests/evidence/test_store.py tests/evidence/test_review.py -x -q && uv run ruff check ohm_ai/evidence` | ❌ W0 | ⬜ pending |
| 02-02-T1 | 02 | 1 | EVID-02, EVID-10 | T-02-02-01, T-02-02-02, T-02-02-03 | golden asset round-trip; column-mapping proposal surfaces unmapped_columns (never silent drop) | unit | `uv run pytest tests/evidence/test_assets.py -x -q && uv run ruff check ohm_ai/evidence/parsers` | ❌ W0 | ⬜ pending |
| 02-03-T1 | 03 | 1 | EVID-04 | T-02-03-01, T-02-03-02, T-02-03-03, T-02-03-04 | vendor-detect → adapter; rule_index order + synthesized implicit-deny; fail-loud UnknownDialectError on FortiGate/garbage | unit | `uv run pytest tests/evidence/test_firewall.py -x -q && uv run ruff check ohm_ai/evidence/parsers/firewall` | ❌ W0 | ⬜ pending |
| 02-04-T1 | 04 | 1 | EVID-05 | T-02-04-01, T-02-04-02 | golden Nessus round-trip; shared severity table; XXE/bomb rejected by defusedxml | unit | `uv run pytest tests/evidence/test_vuln.py -x -q -k "nessus or severity or xxe" && uv run ruff check ohm_ai/evidence/parsers/vuln/nessus.py ohm_ai/evidence/parsers/vuln/severity.py` | ❌ W0 | ⬜ pending |
| 02-04-T2 | 04 | 1 | EVID-05 | T-02-04-03, T-02-04-04, T-02-04-05, T-02-04-06 | best-effort Tenable.ot/Claroty/Dragos golden round-trips w/ unverified-schema caveat; unknown schema → UnknownSchemaError (no guessing); CSV/JSON injection-safe | unit | `uv run pytest tests/evidence/test_vuln.py -x -q && uv run ruff check ohm_ai/evidence/parsers/vuln` | ❌ W0 | ⬜ pending |
| 02-05-T1 | 05 | 1 | EVID-03, EVID-06, EVID-07 | T-02-05-01, T-02-05-02, T-02-05-03, T-02-05-04 | PyMuPDF/Docling text + page/paragraph spans; no chunking/embedding (Open Q2 grep gate); offline parse | unit | `uv run pytest tests/evidence/test_documents.py -x -q && uv run ruff check ohm_ai/evidence/parsers/documents.py` | ❌ W0 | ⬜ pending |
| 02-06-T1 | 06 | 1 | EVID-08 | T-02-06-01, T-02-06-02, T-02-06-03, T-02-06-04 | labels-only TopologyDraft(status=draft), empty edges; require_confirmed_topology gate blocks analysis until confirmed | unit | `uv run pytest tests/evidence/test_diagram.py -x -q && uv run ruff check ohm_ai/evidence/parsers/diagram.py ohm_ai/evidence/topology_gate.py` | ❌ W0 | ⬜ pending |
| 02-06-CP1 | 06 | 1 | EVID-08 | T-02-06-03 | human-verify: extracted labels match source diagram, edges empty, gate blocks until confirmed | manual (checkpoint:human-verify) | `uv run python -c "from ohm_ai.evidence.parsers.diagram import parse_diagram; items = parse_diagram('tests/evidence/fixtures/diagram/network.png', 'demo-eng'); print(items[0].payload)"` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures (per-engagement tmp dir, golden-file loader)
- [ ] `tests/fixtures/` — golden input/output pairs per evidence type (asset CSV, IOS ACL, Junos/PAN config, Nessus `.nessus`, Tenable.ot/Claroty CSV, Dragos JSON, sample PDF, diagram image)
- [ ] `pytest` + `pytest-asyncio` install via `uv` — no framework detected yet (greenfield)

*Each evidence-type parser ships with at least one valid-input golden fixture and one malformed/unknown-dialect/unknown-schema fixture asserting a loud failure.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Network-diagram topology draft is visually correct before confirmation | EVID-08 | Topology edges are not machine-extractable; assessor must eyeball the draft against the source diagram | Load a sample diagram, generate the label/draft extraction, confirm the draft contract surfaces extracted labels and blocks downstream analysis until `status: confirmed` (see 02-06-CP1) |

*Automated coverage handles parse correctness, normalization round-trips, fail-loud behavior, and the confirmation-gate state machine; only the human visual confirmation of EVID-08 draft accuracy is inherently manual.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
</content>
