"""CSF 2.0 ID allow-list loader + load-time gate (D-10).

The allow-list is the load-bearing correctness control of this phase: it rejects
withdrawn CSF 1.1 subcategory IDs (e.g. ``ID.GV-01``, ``PR.AC-01``) that NIST retains
in the same JSON tree for crosswalk continuity (RESEARCH Pitfall 1).

In this skeleton the allow-list is a TINY committed fixture set; the full 106-id
de-withdrawn allow-list lands in Plan 01-02. The *mechanism* (in-list passes, stray
raises, GOVERN must be present) is fully implemented and tested here.

Local-first: the allow-list is a committed JSON fixture, never fetched at runtime.
"""

from __future__ import annotations

import json
from pathlib import Path


def load_csf_allowlist(path: str | Path) -> set[str]:
    """Load the committed CSF 2.0 allow-list fixture into a set of subcategory IDs.

    The JSON file has an ``ids`` array plus a ``_provenance`` note (ignored here).
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = data["ids"]
    if not isinstance(ids, list):
        raise ValueError("allow-list 'ids' must be a JSON array")
    return {str(i) for i in ids}


def gate_csf_ids(referenced_ids: set[str], allowlist: set[str]) -> None:
    """Fail loudly (D-10) if any referenced CSF id is outside the allow-list.

    Also asserts GOVERN (``GV.*``) is present in the allow-list, which catches a
    withdrawn/1.1 export (CSF 1.1 had no GOVERN function — RESEARCH §State of the Art).

    Raises:
        ValueError: if ``referenced_ids`` contains an id not in ``allowlist``, or if
            the allow-list itself lacks any ``GV.*`` (GOVERN) id.
    """
    if not any(i.startswith("GV.") for i in allowlist):
        raise ValueError(
            "GOVERN function (GV.*) missing from CSF allow-list — "
            "wrong or withdrawn CSF 1.1 export"
        )
    stray = referenced_ids - allowlist
    if stray:
        raise ValueError(
            f"Non-CSF-2.0 subcategory IDs referenced (not in allow-list): {sorted(stray)}"
        )
