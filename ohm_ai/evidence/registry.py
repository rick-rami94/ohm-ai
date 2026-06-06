"""Extensible parser-dispatch registry — the seam every Wave-1 evidence slice plugs into.

Each Wave-1 slice (assets/firewall/vuln/documents/diagram) self-registers its parser here
via ``register_parser``, so they never need to edit ``ingest.py``. ``get_parser`` raises
``UnknownEvidenceTypeError`` on an unregistered type (fail loud, never silent skip —
Anti-Patterns / threat T-02-05).

A parser has the signature::

    Parser = Callable[[Path, str], list[EvidenceItem]]
             #          blob_path, engagement_id

It receives the stored (content-addressed) blob path and the engagement_id, and returns a
list of EvidenceItems each already stamped with that engagement_id + Provenance.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ohm_ai.evidence.errors import UnknownEvidenceTypeError
from ohm_ai.evidence.model import EvidenceItem

Parser = Callable[[Path, str], list[EvidenceItem]]

_REGISTRY: dict[str, Parser] = {}


def register_parser(evidence_type: str, fn: Parser) -> None:
    """Register a parser for an evidence_type. Last registration wins (idempotent re-register)."""
    _REGISTRY[evidence_type] = fn


def get_parser(evidence_type: str) -> Parser:
    """Return the parser for evidence_type, or raise UnknownEvidenceTypeError (fail loud)."""
    try:
        return _REGISTRY[evidence_type]
    except KeyError as exc:
        raise UnknownEvidenceTypeError(
            f"No parser registered for evidence_type {evidence_type!r}. "
            f"Refusing to silently skip."
        ) from exc


def is_registered(evidence_type: str) -> bool:
    """Whether a parser is registered for evidence_type."""
    return evidence_type in _REGISTRY


def clear_registry() -> None:
    """Remove all registered parsers (test hook)."""
    _REGISTRY.clear()
