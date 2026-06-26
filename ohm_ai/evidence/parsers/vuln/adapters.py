"""Pluggable ``VulnAdapter`` interface + the adapter registry for EVID-05.

Every vendor adapter implements the same small interface:

- ``source_tool``  — the Literal tag stamped on each ``VulnFinding``.
- ``can_handle(path, head)`` — cheap format/content sniff used by ``dispatch``.
- ``parse(path, engagement_id)`` — produce normalized ``EvidenceItem``s.

Adapters share ``build_item`` (which stamps ``Provenance`` + ``engagement_id``) and the
SINGLE shared ``normalize_severity`` table, so severity normalization can never drift
per-vendor. ``NessusAdapter`` delegates to the proven ``parse_nessus``; the three non-Nessus
adapters are best-effort (SCHEMA_UNVERIFIED) and live in their own modules.

Hardening a vendor later = edit that vendor's column map + replace its golden fixture with a
real/sanitized sample. No edits to dispatch logic beyond the adapter list.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from ohm_ai.evidence.model import EvidenceItem
from ohm_ai.evidence.parsers.vuln.claroty import ClarotyAdapter
from ohm_ai.evidence.parsers.vuln.dragos import DragosAdapter
from ohm_ai.evidence.parsers.vuln.nessus import parse_nessus
from ohm_ai.evidence.parsers.vuln.tenable_ot import TenableOtAdapter


@runtime_checkable
class VulnAdapter(Protocol):
    """Structural interface every vendor adapter implements.

    A Protocol (not a nominal base class) so vendor adapters in their own modules satisfy it
    by shape — without importing this module and creating a circular dependency.
    """

    source_tool: str

    def can_handle(self, path: Path, head: bytes) -> bool:
        """Cheap sniff: does this adapter claim the file? (extension + content head)."""
        ...

    def parse(self, path: Path, engagement_id: str) -> list[EvidenceItem]:
        """Parse the file into normalized EvidenceItems (or raise UnknownSchemaError)."""
        ...


class NessusAdapter:
    """Fully-proven Nessus v2 ``.nessus`` adapter — delegates to ``parse_nessus``."""

    source_tool = "nessus"

    def can_handle(self, path: Path, head: bytes) -> bool:
        if path.suffix.lower() == ".nessus":
            return True
        sniff = head[:8192]
        return b"NessusClientData" in sniff or b"<Report" in sniff

    def parse(self, path: Path, engagement_id: str) -> list[EvidenceItem]:
        return parse_nessus(path, engagement_id)


# The ordered list of adapter instances dispatch consults (first can_handle wins).
ADAPTERS: list[VulnAdapter] = [
    NessusAdapter(),
    TenableOtAdapter(),
    ClarotyAdapter(),
    DragosAdapter(),
]
