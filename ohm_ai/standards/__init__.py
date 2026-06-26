"""Standards-as-data spine for Ohm AI (Phase 01).

Deterministic, local-first, no-LLM NIST control catalog — NIST CSF 2.0 and SP 800-53
Rev 5 (with the SP 800-82 Rev 3 OT overlay) — plus a bidirectional CSF <-> 800-53
crosswalk resolver sourced from the official NIST OLIR mappings (ADR-001).

Public API:
    get_requirement, list_by_framework   -- catalog query (catalog.py)
    to_csf, to_800_53                    -- crosswalk resolver (crosswalk.py)

Source of truth = git-tracked seed files under ``data/seeds/`` (D-08); the SQLite
``data/catalog.db`` is a rebuildable build artifact (``.gitignore``d).
"""

from ohm_ai.standards.allowlist import gate_csf_ids, load_csf_allowlist
from ohm_ai.standards.build import build
from ohm_ai.standards.catalog import get_requirement, list_by_framework
from ohm_ai.standards.crosswalk import to_800_53, to_csf
from ohm_ai.standards.models import (
    Baseline,
    CrosswalkEdge,
    DatasetVersion,
    Relationship,
    Requirement,
)

__all__ = [
    "build",
    "get_requirement",
    "list_by_framework",
    "to_csf",
    "to_800_53",
    "load_csf_allowlist",
    "gate_csf_ids",
    "Requirement",
    "CrosswalkEdge",
    "DatasetVersion",
    "Relationship",
    "Baseline",
]
