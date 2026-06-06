---
phase: 02-evidence-pipeline
plan: 06
subsystem: evidence-pipeline
tags: [evidence, diagram, ocr, topology, gate, EVID-08]
status: paused-at-checkpoint
requires:
  - 02-01 (EvidenceItem + TopologyDraft payload, registry, store, errors — frozen contract)
provides:
  - ohm_ai.evidence.parsers.diagram (parse_diagram, run_ocr seam; self-registers "diagram")
  - ohm_ai.evidence.topology_gate (require_confirmed_topology gate + confirm_topology transition)
affects:
  - Phase 4 zones/conduits analysis (must call require_confirmed_topology before consuming a TopologyDraft)
tech-stack:
  added:
    - rapidocr-onnxruntime (OPTIONAL [ocr] extra only — not installed by default; lazily imported behind run_ocr seam)
  patterns:
    - "Seam-injected external engine: run_ocr lazily imports the OCR backend; tests monkeypatch the seam for determinism"
    - "Labels-only + human-owned graph: OCR fills labels, assessor owns nodes/edges (Pattern 4)"
    - "Code-enforced state gate: status flag in code, not config, blocks downstream analysis"
key-files:
  created:
    - ohm_ai/evidence/parsers/diagram.py
    - ohm_ai/evidence/topology_gate.py
    - ohm_ai/evidence/parsers/__init__.py
    - tests/evidence/test_diagram.py
    - tests/evidence/fixtures/diagram/network.png
    - tests/evidence/fixtures/diagram/expected_labels.json
  modified: []
decisions:
  - "OCR behind a run_ocr(path)->list[str] seam: rapidocr-onnxruntime has no Python 3.14 / macOS x86_64 wheel, so it stays in the optional [ocr] extra; the seam keeps the suite green and deterministic without it"
  - "parse_diagram NEVER fills nodes/edges — OCR yields labels only; the graph is assessor-owned (T-02-06-01)"
  - "confirm_topology writes assessor-supplied nodes/edges and flips status=confirmed + review_status=CONFIRMED, then persists via the per-engagement store"
metrics:
  duration: ~20m
  completed: 2026-06-05
  tasks_completed: 1
  tasks_total: 2
  tasks_remaining: "02-06-CP1 (human-verify checkpoint — awaiting assessor approval)"
---

# Phase 2 Plan 06: Assisted Network-Diagram Extraction + Topology Confirmation Gate (EVID-08) Summary

OCR extracts text LABELS ONLY into a `TopologyDraft(status="draft")` (empty nodes/edges); a code-enforced gate (`require_confirmed_topology`) blocks downstream zones/conduits analysis until the assessor supplies the graph and `confirm_topology` flips status to `"confirmed"`. The real OCR engine sits behind a `run_ocr` seam so the contract is fully testable without the (optional, unavailable-here) `[ocr]` extra.

## What Was Built

- **`ohm_ai/evidence/parsers/diagram.py`** — `parse_diagram(path, engagement_id) -> list[EvidenceItem]` builds a `TopologyDraft(status="draft", labels=<ocr>, nodes=[], edges=[])` wrapped in an `EvidenceItem` with OCR `Provenance` (`extraction_confidence=0.8 < 1.0`). The OCR call is isolated behind `run_ocr(path) -> list[str]`, which lazily imports `rapidocr_onnxruntime` and raises an actionable "install the `[ocr]` extra" `RuntimeError` when unavailable. RapidOCR's `[box, text, score]` output is reduced to **text only** — geometry is never turned into edges. Self-registers via `register_parser("diagram", parse_diagram)` at import (no edits to `registry.py`/`model.py`). Includes a lazy-PIL image-dimension guard (decompression-bomb DoS, T-02-06-03) and a structured-source TODO (Visio `.vsdx`/drawio XML give real edges; v1 ships OCR-labels-only).
- **`ohm_ai/evidence/topology_gate.py`** — `require_confirmed_topology(item)` raises `TopologyNotConfirmedError` when a topology payload's status != `"confirmed"` (no-op for non-topology payloads, so Phase 4 can call it unconditionally). `confirm_topology(item_id, engagement_id, root, *, nodes, edges)` writes the **assessor-supplied** nodes/edges, flips `status="confirmed"` and `review_status=CONFIRMED`, and persists via the per-engagement store; fails loud (`KeyError`/`TypeError`) on a missing or non-topology record.
- **Tests + fixtures** — `tests/evidence/test_diagram.py` (11 tests) injects the `run_ocr` seam with the golden labels and asserts: draft status, labels == golden, empty nodes/edges, OCR provenance < 1.0, gate raises on draft / passes after confirm, confirmed edges came from the assessor (not OCR), persistence, non-topology no-op, and self-registration. A real-OCR smoke test is gated by `pytest.importorskip("rapidocr_onnxruntime")`. Fixtures: a pure-stdlib-generated `network.png` rendering five OT device labels (`PLC-01, HMI-02, SWITCH-A, FIREWALL, RTU-3`) and `expected_labels.json`.

## Verification

- `uv run pytest tests/evidence/test_diagram.py -q` → **11 passed, 1 skipped** (real-OCR smoke skipped: `[ocr]` extra not installed).
- `uv run pytest -q` (full suite) → **44 passed, 1 skipped** — no regressions in the frozen 02-01 contract.
- `uv run ruff check ohm_ai/evidence/parsers/diagram.py ohm_ai/evidence/topology_gate.py tests/evidence/test_diagram.py` → **All checks passed.**
- Acceptance greps: `register_parser("diagram"` ✓, `TopologyNotConfirmedError` in gate ✓, `def require_confirmed_topology` ✓.

## TDD Gate Compliance

- RED commit `f7b834d` — `test(02-06)`: failing test + fixtures (ImportError, modules absent).
- GREEN commit `923822d` — `feat(02-06)`: parser + gate; suite goes green.
- REFACTOR: not needed (code clean; only a ruff import-order fix folded into GREEN).

## Deviations from Plan

### Environment deviation (pre-authorized in task brief)

**1. [Env] OCR engine is optional + seam-injected.** `rapidocr-onnxruntime` (pulls `onnxruntime`) has **no installable wheel** for this environment (Python 3.14 + macOS x86_64), so it lives in the optional `[ocr]` extra and is NOT installed by default. Per the task's `<wave_0_context_and_env_deviation>` brief, the OCR step is implemented behind a `run_ocr(image_path) -> list[str]` seam: tests monkeypatch the seam to inject the golden `expected_labels.json` labels, so the labels-only-draft + confirmation-gate contract is verified deterministically without a live OCR engine. A real-OCR smoke test is gated by `pytest.importorskip`. This is the documented Wave-0 deviation, not new scope.

### Rule 2 — auto-added critical functionality (threat mitigations)

**2. [Rule 2 — Security] Image dimension guard at the OCR boundary (T-02-06-03).** Added `_guard_image_size` (lazy-PIL) rejecting > ~64 MP images before OCR, complementing the ingest-level byte cap. PIL is not a hard dependency — if absent the guard is a no-op and the ingest byte cap still applies.

Otherwise the plan was executed as written.

## Checkpoint Status (02-06-CP1 — human-verify, NOT auto-approved)

This plan is `autonomous: false`. Task 1 is complete and committed; the second task is a `checkpoint:human-verify` gate that requires the assessor to eyeball the extracted labels against the source diagram and confirm the gate blocks until confirmed. Per the checkpoint protocol this was **NOT auto-approved** — a `## CHECKPOINT REACHED` message was returned to the orchestrator.

**Note for the assessor:** the plan's verify command (`parse_diagram(... network.png ...)`) invokes the live OCR path, which raises a clear `RuntimeError` here because the `[ocr]` extra is not installed in this environment. To run the live demo, install the extra on a supported machine: `uv pip install -e '.[ocr]'` and pre-cache the RapidOCR ONNX models. The deterministic contract (labels-only draft, empty edges, gate blocks until confirmed) is already proven green via the seam-injected tests above.

## Self-Check: PASSED

- FOUND: ohm_ai/evidence/parsers/diagram.py
- FOUND: ohm_ai/evidence/topology_gate.py
- FOUND: tests/evidence/test_diagram.py
- FOUND: tests/evidence/fixtures/diagram/network.png
- FOUND: tests/evidence/fixtures/diagram/expected_labels.json
- FOUND commit: f7b834d (RED)
- FOUND commit: 923822d (GREEN)
