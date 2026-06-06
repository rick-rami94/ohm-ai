---
phase: 1
slug: standards-as-data-crosswalk-foundation
status: planned
nyquist_compliant: true
wave_0_complete: false
created: 2026-06-05
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> This phase has **no LLM** — determinism is fully achievable and must be tested.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.x (host 9.0.2) |
| **Config file** | none yet — add `pyproject.toml [tool.pytest.ini_options]` in Wave 0 |
| **Quick run command** | `uv run pytest tests/standards -x -q` |
| **Full suite command** | `uv run pytest -q` |
| **Estimated runtime** | ~5–15 seconds (no model inference; pure data + SQLite) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/standards -x -q`
- **After every plan wave:** Run `uv run pytest -q`
- **Before `/gsd:verify-work`:** Full suite must be green (especially the CSF allow-list gate and rebuild-determinism test)
- **Max feedback latency:** ~15 seconds

---

## Per-Task Verification Map

| Req / Success Criterion | Plan | Wave | Behavior | Test Type | Automated Command | File Exists |
|--------|------|------|----------|-----------|-------------------|-------------|
| SC1 / STD-01 | 01-01, 01-03 | 1, 2 | Catalog query returns structured records for all 4 frameworks with stable IDs + edition metadata | unit | `uv run pytest tests/standards/test_catalog.py -x` | ❌ W0 |
| SC2 / STD-02 | 01-01, 01-03 | 1, 2 | Built artifact + seeds contain zero verbatim 62443 text; `verbatim_source_ref` seam present/empty | unit | `uv run pytest tests/standards/test_catalog.py::test_no_verbatim_62443 -x` | ❌ W0 |
| SC3 / STD-03, STD-04 | 01-01, 01-04 | 1, 3 | `to_csf()` / `to_62443()` deterministic, many-to-many, carry provenance (source, csf_version, bridge flag) | unit | `uv run pytest tests/standards/test_crosswalk.py -x` | ❌ W0 |
| SC4 / D-10 | 01-01, 01-02 | 1, 2 | Every emitted CSF id ∈ 106-id allow-list; GOVERN present; zero withdrawn/1.1 ids; build fails on a planted stray id | unit | `uv run pytest tests/standards/test_allowlist_gate.py -x` | ❌ W0 |
| D-08 | 01-01 | 1 | Two clean rebuilds from identical seeds produce content-identical SQLite | unit | `uv run pytest tests/standards/test_build_determinism.py -x` | ❌ W0 |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky · Plan/Wave columns populated by the planner.*

---

## Wave 0 Requirements

- [ ] `pyproject.toml` `[tool.pytest.ini_options]` + `uv` dev deps (pytest, ruff)
- [ ] `tests/standards/conftest.py` — fixture that builds a temp SQLite from a small fixture seed set
- [ ] `tests/standards/test_allowlist_gate.py` — covers SC4 (count == 106, GOVERN present, planted-stray-id raises)
- [ ] `tests/standards/test_crosswalk.py` — covers SC3 (bidirectional, provenance, many-to-many)
- [ ] `tests/standards/test_build_determinism.py` — covers D-08
- [ ] `tests/standards/test_catalog.py` — covers SC1/SC2 (records present; no-verbatim assertion)
- [ ] Committed fixtures: a tiny `csf_2_0_allowlist.json` + a planted-bad-id seed for the negative test

*The de-withdrawal of the CSF allow-list (filter `withdraw_reason` → 106 clean IDs) is the load-bearing assertion of this phase — `test_allowlist_gate.py` MUST plant a withdrawn 1.1 ID (e.g. `ID.GV-01`, `PR.AC-01`) and assert the build rejects it.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 62443 ID-skeleton inventory is correct & complete | STD-01 / D-07 | Requires Rick's licensed-copy domain expertise; cannot be auto-derived | Rick reviews the scaffolded SR/RE, ZCR, and SPE ID lists against his licensed 62443 copies and confirms before rubric authoring |
| Authored rubric prose is accurate paraphrase, zero verbatim | STD-02 / D-02 | Human domain + legal judgment | Rick authors/reviews each rubric field; spot-check no clause is verbatim |
| CSF 1.1→2.0 bridge mappings are substantively correct | STD-03 / D-06 | Expert judgment on mapping equivalence | Rick reviews each `bridged_from_1_1=true` row; rows with no clean 2.0 target are flagged for review |

---

## Validation Sign-Off

- [ ] All tasks have automated verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** planned — Wave 0 test scaffolding lands in Plan 01-01 (all four test files + conftest); Plan/Wave columns populated.
