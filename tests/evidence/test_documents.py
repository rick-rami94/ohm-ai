"""Tests for the document extraction slice (EVID-03 / EVID-06 / EVID-07).

Golden round-trip on a clean text PDF via the PyMuPDF fast path; deterministic assertion
that the Docling fallback is SELECTED for a low-text/structured doc (without requiring a
live Docling model download); subtype carry-through; span + engine provenance.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ohm_ai.evidence.model import DocumentEvidence, EvidenceItem
from ohm_ai.evidence.parsers import documents as documents_mod
from ohm_ai.evidence.parsers.documents import (
    DoclingUnavailableError,
    PyMuPDFUnavailableError,
    decide_engine,
    extract_text_fast,
    parse_document,
)
from ohm_ai.evidence.registry import get_parser, is_registered

FIXTURES = Path(__file__).parent / "fixtures" / "documents"
NOTES_PDF = FIXTURES / "interview_notes.pdf"
POLICY_PDF = FIXTURES / "policy.pdf"
EXPECTED_NOTES = FIXTURES / "expected_notes.json"


def _expected() -> dict:
    return json.loads(EXPECTED_NOTES.read_text())


# ---- golden PyMuPDF round-trip ------------------------------------------------------------
def test_clean_pdf_blocks_match_golden():
    """EVID-03: parsed interview_notes.pdf blocks structurally equal expected_notes.json."""
    items = parse_document(NOTES_PDF, "eng-A", "interview_notes")
    expected = _expected()
    payload = items[0].payload
    assert isinstance(payload, DocumentEvidence)
    assert payload.blocks == expected["blocks"]
    assert payload.text == expected["text"]


def test_clean_pdf_uses_pypdf_engine():
    """The clean PDF takes the default pypdf fast path; Provenance records the engine."""
    items = parse_document(NOTES_PDF, "eng-A", "interview_notes")
    assert all(item.provenance.parser == "pypdf" for item in items)
    assert all(item.provenance.extraction_confidence == 1.0 for item in items)


def test_every_block_has_page_span():
    """Every block carries a SourceSpan with a non-null 1-based page + char offsets."""
    items = parse_document(NOTES_PDF, "eng-A", "interview_notes")
    assert items, "expected at least one block"
    for item in items:
        span = item.provenance.span
        assert span.page is not None and span.page >= 1
        assert span.char_start is not None and span.char_end is not None
        assert span.char_end >= span.char_start


def test_char_spans_index_into_concatenated_text():
    """Each block's char span slices the concatenated DocumentEvidence.text back to its text."""
    items = parse_document(NOTES_PDF, "eng-A", "interview_notes")
    payload = items[0].payload
    assert isinstance(payload, DocumentEvidence)
    for item, block in zip(items, payload.blocks, strict=True):
        span = item.provenance.span
        assert payload.text[span.char_start : span.char_end] == block["text"]


def test_text_concatenates_blocks():
    """DocumentEvidence.text is the newline-join of the block texts (normalized rendering)."""
    items = parse_document(NOTES_PDF, "eng-A", "interview_notes")
    payload = items[0].payload
    assert isinstance(payload, DocumentEvidence)
    assert payload.text == "\n".join(b["text"] for b in payload.blocks)


# ---- engine-selection seam (deterministic, no live Docling) -------------------------------
def test_decide_engine_falls_back_on_low_text():
    """The heuristic selects Docling when PyMuPDF yields little/no text (policy.pdf)."""
    pages = extract_text_fast(POLICY_PDF)
    assert decide_engine(pages) == "docling"


def test_decide_engine_keeps_pypdf_on_clean_text():
    """The heuristic keeps the default fast path for a clean text PDF."""
    pages = extract_text_fast(NOTES_PDF)
    assert decide_engine(pages) == "pypdf"


def test_fallback_selected_for_structured_doc(monkeypatch):
    """policy.pdf is routed to the Docling engine; assert SELECTION via a stubbed seam.

    We stub the lazily-imported Docling extractor so the fallback PATH is exercised
    deterministically without a live model download (pre-cache note: T-02-05-01).
    """
    stub_blocks = [{"page": 1, "paragraph_index": 0, "text": "Section 1. Access Control Policy."}]

    def fake_docling_extract(path: Path) -> list[dict]:
        return stub_blocks

    monkeypatch.setattr(documents_mod, "_docling_extract", fake_docling_extract)
    items = parse_document(POLICY_PDF, "eng-A", "policy")
    assert all(item.provenance.parser == "docling" for item in items)
    assert items[0].payload.blocks == stub_blocks


def test_docling_unavailable_raises_clear_error():
    """When Docling is selected but the [docs] extra is missing, raise an actionable error."""
    pytest.importorskip  # noqa: B018  (importorskip referenced for intent; see guard below)
    try:
        import docling  # noqa: F401
    except ImportError:
        with pytest.raises(DoclingUnavailableError, match=r"\[docs\] extra|uv sync --extra docs"):
            parse_document(POLICY_PDF, "eng-A", "policy", force_engine="docling")
    else:  # pragma: no cover - only when the optional extra is installed
        pytest.skip("docling installed; clear-error path not exercised")


def test_pymupdf_engine_is_opt_in_and_errors_when_absent():
    """force_engine='pymupdf' raises an actionable error when the AGPL [pymupdf] extra is absent.

    The MIT core defaults to pypdf and never imports AGPL code; PyMuPDF is opt-in only.
    """
    try:
        import fitz  # noqa: F401
    except ImportError:
        with pytest.raises(PyMuPDFUnavailableError, match=r"\[pymupdf\] extra|--extra pymupdf"):
            parse_document(NOTES_PDF, "eng-A", "interview_notes", force_engine="pymupdf")
    else:  # pragma: no cover - only when the optional extra is installed
        items = parse_document(NOTES_PDF, "eng-A", "interview_notes", force_engine="pymupdf")
        assert all(item.provenance.parser == "pymupdf" for item in items)


@pytest.mark.parametrize("subtype", ["interview_notes", "policy", "prior_assessment"])
def test_evidence_subtype_carried_through(subtype):
    """EVID-03/06/07: evidence_subtype passes through unchanged on one DocumentEvidence model."""
    items = parse_document(NOTES_PDF, "eng-A", subtype)
    payload = items[0].payload
    assert isinstance(payload, DocumentEvidence)
    assert payload.evidence_subtype == subtype


# ---- contract: self-registration + engagement scoping ------------------------------------
def test_parser_self_registers_as_document():
    """Importing the slice registers a 'document' parser (never edits registry.py)."""
    assert is_registered("document")
    assert get_parser("document") is parse_document


def test_items_stamped_with_engagement_id():
    """Parser stamps every item with the given engagement_id (EVID-01)."""
    items = parse_document(NOTES_PDF, "eng-XYZ", "interview_notes")
    assert items and all(item.engagement_id == "eng-XYZ" for item in items)
    assert all(isinstance(item, EvidenceItem) for item in items)
