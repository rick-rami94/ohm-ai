"""EVID-08 diagram parser: RapidOCR labels-only extraction -> TopologyDraft(draft).

The load-bearing contract (02-RESEARCH Pattern 4; PITFALLS Pitfall 7): OCR extracts text
*labels only* from a network-diagram image. It does **not** and **cannot** reliably extract
the connection graph (edge-F1 < 0.30 even on frontier VLMs). So ``parse_diagram`` produces a
``TopologyDraft(status="draft")`` carrying ``labels`` only — ``nodes`` and ``edges`` stay
EMPTY. The assessor supplies/corrects the graph and confirms it via ``topology_gate``; a
code-enforced gate blocks downstream zones/conduits analysis until ``status="confirmed"``.

OCR seam (ENV note): ``rapidocr-onnxruntime`` pulls ``onnxruntime``, which has no wheel for
this environment (Python 3.14 + macOS x86_64), so it lives in the optional ``[ocr]`` extra and
is NOT installed by default. The real OCR call is isolated behind ``run_ocr(path) -> list[str]``
which lazily imports the engine and raises a clear "install the [ocr] extra" message if it is
unavailable. Tests monkeypatch ``run_ocr`` to inject deterministic labels, so the whole
labels-only + gate contract is verifiable WITHOUT a live OCR engine. Pre-cache the RapidOCR
ONNX models on the assessor machine for offline use (no network egress during parse — threat
T-02-06-02).

Structured-source TODO: if a structured diagram source exists (Visio ``.vsdx`` / drawio XML),
its connector/shape XML gives real edges far more reliably than any image extraction — parse
that directly instead of OCR. v1 ships the labels-only OCR path only; the OCR path NEVER
infers edges (threat T-02-06-01).
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

from ohm_ai.evidence.model import (
    EvidenceItem,
    Provenance,
    SourceSpan,
    TopologyDraft,
)
from ohm_ai.evidence.registry import register_parser

# OCR is heuristic, not deterministic — provenance confidence stays below 1.0 so downstream
# traceability records that these labels came from OCR, not a deterministic parser.
_OCR_CONFIDENCE = 0.8
_OCR_PARSER = "rapidocr-onnxruntime"
_OCR_PARSER_VERSION = "1.4.4"

# Bound image dimensions before handing bytes to OCR — a malicious/huge image is a
# decompression-bomb DoS vector (threat T-02-06-03). Ingest already size-caps the blob
# (isolation.store_blob); this is the second, dimension-level guard at the OCR boundary.
_MAX_IMAGE_PIXELS = 64_000_000  # ~64 megapixels


def run_ocr(image_path: Path | str) -> list[str]:
    """Run local OCR on a diagram image, returning detected text labels ONLY.

    This is the SEAM the test suite monkeypatches. It lazily imports the RapidOCR backend so
    importing this module never hard-depends on the optional ``[ocr]`` extra. If the engine is
    not installed, it raises a clear, actionable error rather than a bare ``ImportError``.

    Returns a list of label strings. It NEVER returns or infers edges — the graph is owned by
    the assessor (see module docstring / Pattern 4).
    """
    path = Path(image_path)
    try:
        from rapidocr_onnxruntime import RapidOCR  # lazy: optional [ocr] extra
    except ImportError as exc:  # pragma: no cover - exercised only without the extra
        raise RuntimeError(
            "RapidOCR is not installed. Install the OCR extra to extract diagram labels: "
            "`uv pip install -e '.[ocr]'` (or add a Tesseract fallback). It is optional "
            "because rapidocr-onnxruntime has no wheel for Python 3.14 + macOS x86_64; "
            "pre-cache its ONNX models for offline/air-gapped use."
        ) from exc

    _guard_image_size(path)
    engine = RapidOCR()
    result, _elapsed = engine(str(path))
    if not result:
        return []
    # RapidOCR returns [[box, text, score], ...]; we keep the TEXT only — never geometry as edges.
    labels: list[str] = []
    for entry in result:
        text = entry[1] if len(entry) > 1 else None
        if isinstance(text, str) and text.strip():
            labels.append(text.strip())
    return labels


def _guard_image_size(path: Path) -> None:
    """Reject absurdly large images before OCR (decompression-bomb guard, T-02-06-03).

    Uses a lazy PIL import if available; if PIL is absent we skip silently (the ingest-level
    byte cap still applies), since adding a hard PIL dependency is out of scope for v1.
    """
    try:
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError:
        return
    with Image.open(path) as img:  # pragma: no cover - requires PIL + a real image
        w, h = img.size
        if w * h > _MAX_IMAGE_PIXELS:
            raise ValueError(
                f"diagram image {w}x{h} exceeds {_MAX_IMAGE_PIXELS} pixel cap (DoS guard)"
            )


def parse_diagram(path: Path | str, engagement_id: str) -> list[EvidenceItem]:
    """Parse a network-diagram image into a single labels-only ``TopologyDraft(draft)``.

    Signature matches the registry ``Parser`` contract ``(Path, str) -> list[EvidenceItem]``.
    OCR fills ``labels`` only; ``nodes`` and ``edges`` are left EMPTY for the assessor to own.
    The returned item is stamped with the engagement_id + OCR Provenance (confidence < 1.0).
    """
    image_path = Path(path)
    labels = run_ocr(image_path)  # the seam — tests inject deterministic labels here

    payload = TopologyDraft(
        status="draft",
        labels=labels,
        nodes=[],  # assessor-owned — OCR NEVER fills these
        edges=[],  # assessor-owned — OCR NEVER fills these
    )

    source_file_id = _source_file_id(image_path)
    item = EvidenceItem(
        id=f"{engagement_id}:topology:{hashlib.sha256(source_file_id.encode()).hexdigest()[:16]}",
        engagement_id=engagement_id,
        evidence_type="diagram",
        payload=payload,
        provenance=Provenance(
            span=SourceSpan(source_file_id=source_file_id),
            parser=_OCR_PARSER,
            parser_version=_OCR_PARSER_VERSION,
            extraction_confidence=_OCR_CONFIDENCE,  # OCR is heuristic, not deterministic
            extracted_at=datetime.now(UTC),
        ),
    )
    return [item]


def _source_file_id(path: Path) -> str:
    """Return the sha256-addressed source_file_id for the blob, matching isolation.store_blob."""
    if path.is_file():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return f"sha256:{digest}"
    # Fall back to the (already content-addressed) on-disk name when bytes are unavailable.
    return f"sha256:{path.name}"


# Self-register so the ingest registry can dispatch ".png/.jpg" diagrams to us without editing
# ingest.py or registry.py (the registry is the seam; we plug in here at import).
register_parser("diagram", parse_diagram)
