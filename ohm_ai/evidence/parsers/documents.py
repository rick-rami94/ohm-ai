"""Document extraction slice (EVID-03 / EVID-06 / EVID-07).

Extract normalized text + structural spans from documents (interview notes, policies,
prior assessments) into one ``DocumentEvidence`` payload discriminated by
``evidence_subtype``. The three document evidence types share ONE extraction path; they
differ only by the subtype label carried through to the payload.

Three engines, one seam:

* **pypdf — the fast path (default).** Clean, text-based PDFs. BSD-licensed and pure-Python,
  so it ships in the MIT-licensed core and installs everywhere. Satisfies the EVID-03/06/07
  acceptance (normalized text + page/paragraph spans from clean PDFs).
* **PyMuPDF (``fitz``) — optional high-fidelity engine.** Faster + higher-fidelity on some
  PDFs, but AGPL-3.0, so it is NOT a core dependency: install the ``[pymupdf]`` extra and
  select it via ``force_engine="pymupdf"``. Imported LAZILY (raising a clear "install the
  [pymupdf] extra" message when unavailable) so the core never imports AGPL code.
* **Docling — the structured/scanned fallback.** Tables, multi-column reading order, and
  scanned pages are hard ("Don't Hand-Roll") — defer to the ML pipeline. Docling pulls
  ``torch`` and has NO wheel for this environment (Python 3.14 + macOS x86_64), so it is an
  OPTIONAL ``[docs]`` extra: imported LAZILY inside ``_docling_extract`` and raising a clear
  "install the [docs] extra" message when unavailable.

The engine choice is a testable SEAM (``decide_engine`` / ``force_engine``) so the Docling
fallback can be asserted as SELECTED without a live model download in CI.

Every block carries a ``SourceSpan`` (page, 1-based, + paragraph index + char offsets into
the concatenated text) so Phase 4 citations can anchor to it. The engine that ran is
recorded in ``Provenance.parser``.

SCOPE FENCE (Open Question 2, RESOLVED): Phase 2 stops at normalized text + structure +
spans. Vectorization and RAG segmentation are explicitly NOT done here — they belong to
Phase 4 (RAG-01). This module imports no vector store and no model-inference library.

Pre-cache note (threat T-02-05-01): Docling/RapidOCR fetch models on first run; on the
assessor machine pre-cache them OFFLINE before client work so parsing never egresses.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pypdf import PdfReader

from ohm_ai.evidence.model import (
    DocumentEvidence,
    EvidenceItem,
    Provenance,
    SourceSpan,
)
from ohm_ai.evidence.registry import register_parser

PARSER_VERSION = "documents-v1"

EvidenceSubtype = Literal["interview_notes", "policy", "prior_assessment"]
Engine = Literal["pypdf", "pymupdf", "docling"]

# Below this many extracted characters per page (on average) we treat the PyMuPDF pass as
# "little/no text" — likely a scanned or structure-heavy doc — and fall back to Docling.
_MIN_CHARS_PER_PAGE = 16


class DoclingUnavailableError(RuntimeError):
    """Raised when the Docling fallback is selected but the ``[docs]`` extra is not installed."""


class PyMuPDFUnavailableError(RuntimeError):
    """Raised when the PyMuPDF engine is selected but the ``[pymupdf]`` extra is not installed."""


# ---- block + page model -------------------------------------------------------------------
def _split_paragraphs(page_text: str) -> list[str]:
    """Split a page's text into normalized paragraphs on blank-line boundaries.

    Reading order is preserved; surrounding whitespace is stripped and empty paragraphs are
    dropped so the paragraph_index is stable and citation-friendly.
    """
    normalized = page_text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs: list[str] = []
    for segment in normalized.split("\n\n"):
        text = " ".join(line.strip() for line in segment.split("\n") if line.strip())
        text = text.strip()
        if text:
            paragraphs.append(text)
    return paragraphs


def extract_text_fast(path: Path) -> list[str]:
    """pypdf fast path (default engine): return per-page extracted text (index 0 == page 1).

    Pure-Python + BSD-licensed, so it ships in the MIT core. Used both as the default
    extractor and as the cheap first pass that feeds ``decide_engine``.
    """
    reader = PdfReader(str(path))
    return [(page.extract_text() or "") for page in reader.pages]


def extract_text_pymupdf(path: Path) -> list[str]:
    """Optional PyMuPDF engine: per-page text via ``fitz`` (the ``[pymupdf]`` AGPL extra).

    Imported LAZILY so the core never imports AGPL code; raises an actionable error when the
    ``[pymupdf]`` extra is not installed (the caller surfaces it; we never silently degrade).
    """
    try:
        import fitz  # PyMuPDF — AGPL-3.0; only loaded when explicitly selected
    except ImportError as exc:  # pragma: no cover - exercised only without the [pymupdf] extra
        raise PyMuPDFUnavailableError(
            "The PyMuPDF engine was selected but PyMuPDF is not installed. It is an optional, "
            "AGPL-3.0 extra: install it with `uv sync --extra pymupdf`. The default pypdf "
            "engine needs no extra and handles clean text PDFs."
        ) from exc

    pages: list[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            pages.append(page.get_text("text"))
    return pages


def _blocks_from_pages(pages: list[str]) -> list[dict]:
    """Turn per-page text into ordered (page, paragraph_index, text) blocks (1-based page)."""
    blocks: list[dict] = []
    for page_number, page_text in enumerate(pages, start=1):
        for paragraph_index, paragraph in enumerate(_split_paragraphs(page_text)):
            blocks.append(
                {
                    "page": page_number,
                    "paragraph_index": paragraph_index,
                    "text": paragraph,
                }
            )
    return blocks


def extract_structured(path: Path) -> list[dict]:
    """Docling structured fallback: return (page, paragraph_index, text) blocks.

    Docling is imported LAZILY here so the deterministic core installs without torch. If the
    ``[docs]`` extra is not installed, raise a clear, actionable error instead of a bare
    ImportError (the caller surfaces it; we never silently degrade).
    """
    blocks = _docling_extract(path)
    return blocks


def _docling_extract(path: Path) -> list[dict]:
    """Lazily import Docling and extract blocks. Isolated so it can be patched in tests."""
    try:
        from docling.document_converter import DocumentConverter
    except ImportError as exc:  # pragma: no cover - exercised only without the [docs] extra
        raise DoclingUnavailableError(
            "Docling is required for the structured/scanned fallback but is not installed. "
            "Install the optional document-parsing extra: `uv sync --extra docs` "
            "(note: docling pulls torch, which has no wheel for Python 3.14 + macOS x86_64). "
            "Clean text PDFs do not need Docling — they use the PyMuPDF fast path."
        ) from exc

    document = DocumentConverter().convert(str(path)).document
    blocks: list[dict] = []
    # Docling exposes texts with provenance (page_no); group consecutive texts per page into
    # paragraph-indexed blocks so the output shape matches the PyMuPDF path exactly.
    per_page_counter: dict[int, int] = {}
    for text_item in getattr(document, "texts", []):
        content = (getattr(text_item, "text", "") or "").strip()
        if not content:
            continue
        page_number = _docling_page_no(text_item)
        paragraph_index = per_page_counter.get(page_number, 0)
        per_page_counter[page_number] = paragraph_index + 1
        blocks.append(
            {"page": page_number, "paragraph_index": paragraph_index, "text": content}
        )
    return blocks


def _docling_page_no(text_item: object) -> int:
    """Best-effort 1-based page number from a Docling text item's provenance."""
    prov = getattr(text_item, "prov", None) or []
    if prov:
        page_no = getattr(prov[0], "page_no", None)
        if isinstance(page_no, int) and page_no >= 1:
            return page_no
    return 1


# ---- engine selection seam ----------------------------------------------------------------
def decide_engine(pages: list[str]) -> Engine:
    """Heuristic seam: pick the engine from the PyMuPDF first-pass result.

    Fall back to Docling when PyMuPDF yields little/no text (likely scanned or
    structure/table-heavy, where reading order + tables need the ML pipeline). Otherwise the
    clean-text fast path wins. Kept pure + tiny so the fallback DECISION is unit-testable
    without a live Docling run.
    """
    if not pages:
        return "docling"
    total_chars = sum(len(p.strip()) for p in pages)
    if total_chars < _MIN_CHARS_PER_PAGE * len(pages):
        return "docling"
    return "pypdf"


# ---- the public entrypoint ----------------------------------------------------------------
def _source_file_id(path: Path) -> str:
    """Reconstruct the SourceSpan FK from a content-addressed blob path.

    ``isolation.store_blob`` names the on-disk blob by its sha256 hex digest, exposing the
    FK as ``"sha256:<digest>"``. The parser only receives the path, so we rebuild that FK
    from the filename (the digest), falling back to the raw name for non-blob paths (tests).
    """
    name = path.name
    if len(name) == 64 and all(c in "0123456789abcdef" for c in name):
        return f"sha256:{name}"
    return name


def _build_document_evidence(
    blocks: list[dict], evidence_subtype: EvidenceSubtype
) -> tuple[DocumentEvidence, list[tuple[int, int]]]:
    """Assemble DocumentEvidence; return it + per-block (char_start, char_end) offsets.

    ``text`` concatenates the block texts (newline-joined) so it is a faithful normalized
    rendering, and each block's char span indexes into exactly that string.
    """
    parts: list[str] = []
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for i, block in enumerate(blocks):
        if i > 0:
            cursor += 1  # the "\n" join separator
        start = cursor
        end = start + len(block["text"])
        offsets.append((start, end))
        cursor = end
        parts.append(block["text"])
    text = "\n".join(parts)
    payload = DocumentEvidence(
        evidence_subtype=evidence_subtype,
        text=text,
        blocks=blocks,
    )
    return payload, offsets


def parse_document(
    path: Path,
    engagement_id: str,
    evidence_subtype: EvidenceSubtype = "interview_notes",
    *,
    force_engine: Engine | None = None,
) -> list[EvidenceItem]:
    """Extract one document into EvidenceItems (one per block) with page/paragraph spans.

    PyMuPDF runs first; ``decide_engine`` picks the fast path for clean text or selects the
    Docling fallback for low-text/structured docs. ``force_engine`` overrides the heuristic
    (the test seam for asserting fallback selection deterministically). The engine that ran
    is recorded in ``Provenance.parser``; ``evidence_subtype`` is carried through unchanged.

    Returns one EvidenceItem per block so each citation anchor is an independent record. The
    full DocumentEvidence payload (with all blocks + concatenated text) is attached to every
    item, while each item's Provenance.span pinpoints that item's block.
    """
    pages = extract_text_fast(path)
    engine: Engine = force_engine or decide_engine(pages)

    if engine == "docling":
        blocks = extract_structured(path)
    elif engine == "pymupdf":
        blocks = _blocks_from_pages(extract_text_pymupdf(path))
    else:  # pypdf (default)
        blocks = _blocks_from_pages(pages)

    payload, offsets = _build_document_evidence(blocks, evidence_subtype)
    source_file_id = _source_file_id(path)
    extracted_at = datetime.now(UTC)
    # Deterministic text engines (pypdf/PyMuPDF) == high confidence; Docling/OCR is heuristic.
    confidence = 0.85 if engine == "docling" else 1.0

    items: list[EvidenceItem] = []
    for i, block in enumerate(blocks):
        char_start, char_end = offsets[i]
        span = SourceSpan(
            source_file_id=source_file_id,
            page=block["page"],
            char_start=char_start,
            char_end=char_end,
        )
        provenance = Provenance(
            span=span,
            parser=engine,
            parser_version=PARSER_VERSION,
            extraction_confidence=confidence,
            extracted_at=extracted_at,
        )
        items.append(
            EvidenceItem(
                id=f"{source_file_id}:{block['page']}:{block['paragraph_index']}",
                engagement_id=engagement_id,
                evidence_type="document",
                payload=payload,
                provenance=provenance,
            )
        )
    return items


# Self-register at import (Wave-1 slices never edit registry.py / ingest.py).
register_parser("document", parse_document)
