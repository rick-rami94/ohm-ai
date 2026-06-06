"""Tests for EVID-08: labels-only diagram extraction + topology confirmation gate.

The OCR engine (RapidOCR) is NOT installed by default (it pulls onnxruntime, which has no
Python 3.14 / macOS x86_64 wheel — kept in the optional ``[ocr]`` extra). So every test here
injects the ``run_ocr`` seam with deterministic labels (the ``expected_labels.json`` fixture).
This keeps the suite green WITHOUT the OCR extra and verifies the load-bearing contract:

  * OCR yields LABELS ONLY -> TopologyDraft(status="draft"), nodes==[] and edges==[].
  * The confirmation gate raises until the assessor sets status="confirmed".
  * confirm_topology persists assessor-supplied nodes/edges (NEVER OCR-derived).

A real-OCR smoke test is gated behind ``pytest.importorskip`` so it only runs where the
``[ocr]`` extra is installed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ohm_ai.evidence.errors import TopologyNotConfirmedError
from ohm_ai.evidence.isolation import engagement_db_path
from ohm_ai.evidence.model import EvidenceItem, ReviewStatus, TopologyDraft
from ohm_ai.evidence.parsers import diagram as diagram_mod
from ohm_ai.evidence.parsers.diagram import parse_diagram
from ohm_ai.evidence.store import EvidenceStore
from ohm_ai.evidence.topology_gate import confirm_topology, require_confirmed_topology

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "diagram"
NETWORK_PNG = FIXTURE_DIR / "network.png"


def _expected_labels() -> list[str]:
    data = json.loads((FIXTURE_DIR / "expected_labels.json").read_text(encoding="utf-8"))
    return data["labels"]


@pytest.fixture
def stub_ocr(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Inject the run_ocr seam with the deterministic golden labels (no live RapidOCR)."""
    labels = _expected_labels()
    monkeypatch.setattr(diagram_mod, "run_ocr", lambda _path: list(labels))
    return labels


# ---- parse_diagram: labels-only -> TopologyDraft(draft) --------------------------------
def test_parse_diagram_yields_topology_draft(stub_ocr: list[str]):
    items = parse_diagram(NETWORK_PNG, "eng-A")
    assert len(items) == 1
    item = items[0]
    assert isinstance(item, EvidenceItem)
    assert item.evidence_type == "diagram"
    assert item.engagement_id == "eng-A"
    assert isinstance(item.payload, TopologyDraft)
    assert item.payload.status == "draft"


def test_parse_diagram_labels_match_golden(stub_ocr: list[str]):
    item = parse_diagram(NETWORK_PNG, "eng-A")[0]
    assert item.payload.labels == _expected_labels()


def test_parse_diagram_never_fills_edges_or_nodes(stub_ocr: list[str]):
    item = parse_diagram(NETWORK_PNG, "eng-A")[0]
    # OCR yields labels ONLY — the graph is assessor-owned.
    assert item.payload.nodes == []
    assert item.payload.edges == []


def test_parse_diagram_provenance_is_low_confidence_ocr(stub_ocr: list[str]):
    item = parse_diagram(NETWORK_PNG, "eng-A")[0]
    # OCR is heuristic, not deterministic -> confidence < 1.0 (model contract).
    assert item.provenance.extraction_confidence < 1.0
    assert "ocr" in item.provenance.parser.lower() or "rapidocr" in item.provenance.parser.lower()
    assert item.review_status == ReviewStatus.UNREVIEWED


# ---- the confirmation gate -------------------------------------------------------------
def test_require_confirmed_topology_raises_on_draft():
    item = _draft_item("eng-A", "d1")
    with pytest.raises(TopologyNotConfirmedError):
        require_confirmed_topology(item)


def test_confirm_topology_sets_nodes_edges_and_status(tmp_engagement_root: Path):
    item = _seed_draft(tmp_engagement_root, "eng-A", "d1")
    nodes = [{"id": "n1", "label": "PLC-01"}, {"id": "n2", "label": "HMI-02"}]
    edges = [{"src": "n1", "dst": "n2"}]
    confirmed = confirm_topology(item.id, "eng-A", tmp_engagement_root, nodes=nodes, edges=edges)

    assert confirmed.payload.status == "confirmed"
    assert confirmed.payload.nodes == nodes
    assert confirmed.payload.edges == edges
    assert confirmed.review_status == ReviewStatus.CONFIRMED


def test_gate_passes_only_after_confirm(tmp_engagement_root: Path):
    item = _seed_draft(tmp_engagement_root, "eng-A", "d1")
    # blocked while draft
    with pytest.raises(TopologyNotConfirmedError):
        require_confirmed_topology(item)
    confirmed = confirm_topology(
        item.id, "eng-A", tmp_engagement_root, nodes=[{"id": "n1"}], edges=[]
    )
    # now passes (no raise)
    require_confirmed_topology(confirmed)


def test_confirmed_edges_come_from_assessor_not_ocr(stub_ocr: list[str], tmp_engagement_root: Path):
    # 1) parse via OCR seam -> draft with empty edges
    parsed = parse_diagram(NETWORK_PNG, "eng-A")[0]
    assert parsed.payload.edges == []  # OCR did NOT invent edges
    # 2) persist, then assessor supplies the graph
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    store.save_item(parsed)
    assessor_edges = [{"src": "PLC-01", "dst": "HMI-02", "via": "SWITCH-A"}]
    confirmed = confirm_topology(
        parsed.id, "eng-A", tmp_engagement_root, nodes=[], edges=assessor_edges
    )
    # the edges present are EXACTLY the assessor's, proving they were not OCR-derived
    assert confirmed.payload.edges == assessor_edges


def test_confirm_topology_persists(tmp_engagement_root: Path):
    item = _seed_draft(tmp_engagement_root, "eng-A", "d1")
    confirm_topology(item.id, "eng-A", tmp_engagement_root, nodes=[{"id": "n1"}], edges=[])
    store = EvidenceStore(engagement_db_path(tmp_engagement_root, "eng-A"), "eng-A")
    reloaded = store.get_item("d1", "eng-A")
    assert reloaded is not None
    assert reloaded.payload.status == "confirmed"
    assert reloaded.review_status == ReviewStatus.CONFIRMED


def test_require_confirmed_topology_ignores_non_topology_payloads():
    # Gate is a no-op for non-topology items (it only guards topology).
    from datetime import UTC, datetime

    from ohm_ai.evidence.model import Asset, Provenance, SourceSpan

    item = EvidenceItem(
        id="a1",
        engagement_id="eng-A",
        evidence_type="asset_inventory",
        payload=Asset(name="PLC"),
        provenance=Provenance(
            span=SourceSpan(source_file_id="sha256:x"),
            parser="test",
            parser_version="0.0.1",
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        ),
    )
    # must not raise for a non-topology payload
    require_confirmed_topology(item)


# ---- parser self-registration ----------------------------------------------------------
def test_diagram_parser_self_registers():
    from ohm_ai.evidence.registry import get_parser

    # importing the module registered "diagram"
    fn = get_parser("diagram")
    assert fn is parse_diagram


# ---- real-OCR smoke test (only where the [ocr] extra is installed) ----------------------
def test_real_ocr_smoke_extracts_labels():
    pytest.importorskip(
        "rapidocr_onnxruntime",
        reason="install the [ocr] extra (uv pip install -e '.[ocr]') to run live OCR",
    )
    # When the extra is present, run_ocr must return a non-empty label list for the fixture.
    labels = diagram_mod.run_ocr(NETWORK_PNG)
    assert isinstance(labels, list)
    assert labels, "live OCR returned no labels for the synthetic diagram"


# ---- helpers ---------------------------------------------------------------------------
def _draft_payload() -> TopologyDraft:
    return TopologyDraft(status="draft", labels=["PLC-01", "HMI-02"], nodes=[], edges=[])


def _draft_item(engagement_id: str, item_id: str) -> EvidenceItem:
    from datetime import UTC, datetime

    from ohm_ai.evidence.model import Provenance, SourceSpan

    return EvidenceItem(
        id=item_id,
        engagement_id=engagement_id,
        evidence_type="diagram",
        payload=_draft_payload(),
        provenance=Provenance(
            span=SourceSpan(source_file_id="sha256:img"),
            parser="rapidocr",
            parser_version="1.4.4",
            extraction_confidence=0.8,
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        ),
    )


def _seed_draft(root: Path, engagement_id: str, item_id: str) -> EvidenceItem:
    item = _draft_item(engagement_id, item_id)
    EvidenceStore(engagement_db_path(root, engagement_id), engagement_id).save_item(item)
    return item
