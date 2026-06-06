"""Vuln-scan dispatch (EVID-05) — self-registers ``vuln_scan`` into the 02-01 registry.

``parse_vuln(path, engagement_id)`` sniffs the file (extension + a small content head),
selects the FIRST adapter whose ``can_handle`` returns True, and runs it. If no adapter
claims the file it raises ``UnknownSchemaError`` — never guessing, never a silent empty
return (Anti-Patterns; threat T-02-04-03). Adapter-internal schema mismatches also surface
as ``UnknownSchemaError`` (naming the vendor).

At import time this module calls ``register_parser("vuln_scan", parse_vuln)`` so the ingest
pipeline routes ``.nessus`` / vuln CSV/JSON files here without editing ``ingest.py`` or the
registry. Hardening a vendor = edit that vendor's adapter module + fixture; the dispatch list
lives in ``adapters.ADAPTERS``.
"""

from __future__ import annotations

from pathlib import Path

from ohm_ai.evidence.errors import UnknownSchemaError
from ohm_ai.evidence.model import EvidenceItem
from ohm_ai.evidence.parsers.vuln.adapters import ADAPTERS
from ohm_ai.evidence.registry import register_parser

# Bytes read for the content sniff (cheap; adapters only inspect the header line/markers).
_SNIFF_BYTES = 8192


def parse_vuln(path: str | Path, engagement_id: str) -> list[EvidenceItem]:
    """Route a vuln-scan export to the first matching adapter and parse it.

    Raises ``UnknownSchemaError`` if no adapter recognizes the file (fail loud).
    """
    path = Path(path)
    with path.open("rb") as fh:
        head = fh.read(_SNIFF_BYTES)

    for adapter in ADAPTERS:
        if adapter.can_handle(path, head):
            return adapter.parse(path, engagement_id)

    raise UnknownSchemaError(
        f"no vuln-scan adapter recognized {path.name!r} "
        f"(suffix={path.suffix!r}). Registered adapters: "
        f"{[a.source_tool for a in ADAPTERS]}. Refusing to guess the schema."
    )


# Self-register into the 02-01 registry on import (do NOT edit registry.py).
register_parser("vuln_scan", parse_vuln)
