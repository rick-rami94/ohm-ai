---
phase: 2
slug: evidence-pipeline
status: draft
nyquist_compliant: false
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

> Populated by the planner / nyquist-auditor once PLAN.md task IDs exist. Every EVID
> requirement maps to a deterministic golden-fixture test (input file → expected normalized
> model) plus a fail-loud assertion where the requirement demands it (EVID-04 unknown dialect,
> EVID-08 unconfirmed-topology block).

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 01 | 0 | EVID-* | — | golden fixtures + fail-loud stubs | unit | `uv run pytest -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures (per-engagement tmp dir, golden-file loader)
- [ ] `tests/fixtures/` — golden input/output pairs per evidence type (asset CSV, IOS ACL, Junos/PAN config, Nessus `.nessus`, sample PDF, diagram image)
- [ ] `pytest` + `pytest-asyncio` install via `uv` — no framework detected yet (greenfield)

*Each evidence-type parser ships with at least one valid-input golden fixture and one malformed/unknown-dialect fixture asserting a loud failure.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Network-diagram topology draft is visually correct before confirmation | EVID-08 | Topology edges are not machine-extractable; assessor must eyeball the draft against the source diagram | Load a sample diagram, generate the label/draft extraction, confirm the draft contract surfaces extracted labels and blocks downstream analysis until `status: confirmed` |

*Automated coverage handles parse correctness, normalization round-trips, fail-loud behavior, and the confirmation-gate state machine; only the human visual confirmation of EVID-08 draft accuracy is inherently manual.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
