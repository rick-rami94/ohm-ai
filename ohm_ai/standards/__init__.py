"""Standards-as-data spine for Ohm AI (Phase 01).

Deterministic, local-first, no-LLM control catalog for IEC 62443-3-3/-3-2/-2-1 and
NIST CSF 2.0, plus a bidirectional 62443<->CSF crosswalk resolver.

Public API (re-exported here once the modules land in Tasks 2-3):
    get_requirement, list_by_framework   -- catalog query
    to_csf, to_62443                     -- crosswalk resolver

Source of truth = git-tracked seed files under ``data/seeds/`` (D-08); the SQLite
``data/catalog.db`` is a rebuildable build artifact (``.gitignore``d).
"""
