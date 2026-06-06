"""EVID-08 topology confirmation gate — the code-enforced block before Phase 4 analysis.

OCR yields labels only; the connection graph is a human-owned artifact (02-RESEARCH Pattern 4;
PITFALLS Pitfall 7). This module is the state machine that enforces that contract in CODE, not
config (threat T-02-06-04 — assessor confirmation cannot be bypassed):

  * ``require_confirmed_topology(item)`` raises ``TopologyNotConfirmedError`` whenever a topology
    payload's ``status`` is not ``"confirmed"``. Every downstream zones/conduits analysis in
    Phase 4 calls this BEFORE consuming a TopologyDraft, so an unconfirmed draft can never drive
    scoring. (It is a no-op for non-topology payloads — it only guards topology.)
  * ``confirm_topology(item_id, engagement_id, root, nodes, edges)`` is the assessor's confirm
    transition: it writes the assessor-supplied ``nodes``/``edges`` onto the draft, flips
    ``status="confirmed"`` and ``review_status=CONFIRMED``, and persists. The graph comes from
    the assessor here — OCR never supplies it.

All transitions are engagement-scoped (EVID-01) and persisted via the per-engagement store. We
log ids + scope only, never raw evidence content (PITFALLS Security Mistakes; threat T-02-04).
"""

from __future__ import annotations

import logging
from pathlib import Path

from ohm_ai.evidence.errors import TopologyNotConfirmedError
from ohm_ai.evidence.isolation import engagement_db_path
from ohm_ai.evidence.model import EvidenceItem, ReviewStatus, TopologyDraft
from ohm_ai.evidence.store import EvidenceStore

logger = logging.getLogger(__name__)


def require_confirmed_topology(item: EvidenceItem) -> None:
    """Block downstream analysis unless a topology payload is assessor-confirmed (EVID-08).

    Raises ``TopologyNotConfirmedError`` when ``item`` carries a ``TopologyDraft`` whose status
    is not ``"confirmed"``. A no-op for non-topology payloads (the gate only guards topology),
    so callers can invoke it unconditionally on any EvidenceItem feeding zones/conduits logic.
    """
    payload = item.payload
    if isinstance(payload, TopologyDraft) and payload.status != "confirmed":
        raise TopologyNotConfirmedError(
            "Zones/conduits analysis is blocked until the assessor confirms the topology "
            f"(item={item.id!r}, status={payload.status!r}). OCR yields labels only; the "
            "assessor must supply/correct nodes and edges, then confirm."
        )


def confirm_topology(
    item_id: str,
    engagement_id: str,
    root: Path,
    *,
    nodes: list[dict],
    edges: list[dict],
) -> EvidenceItem:
    """Apply the assessor's nodes/edges, mark the topology confirmed, and persist (EVID-08).

    This is the assessor-owned confirm transition. The supplied ``nodes``/``edges`` become the
    topology graph (OCR never provides them); ``status`` flips to ``"confirmed"`` and
    ``review_status`` to ``CONFIRMED`` (required for topology — review.py contract). Returns the
    updated, persisted item. Raises ``KeyError`` if the item is missing and ``TypeError`` if the
    item is not a topology payload (fail loud — never silently confirm the wrong record).
    """
    store = EvidenceStore(engagement_db_path(root, engagement_id), engagement_id)
    item = store.get_item(item_id, engagement_id)
    if item is None:
        raise KeyError(f"no EvidenceItem {item_id!r} in engagement {engagement_id!r}")
    if not isinstance(item.payload, TopologyDraft):
        raise TypeError(
            f"item {item_id!r} payload is {item.payload.kind!r}, not a topology draft; "
            "refusing to confirm a non-topology record"
        )

    updated_payload = item.payload.model_copy(
        update={
            "status": "confirmed",
            "nodes": nodes,  # assessor-supplied — NOT OCR-derived
            "edges": edges,  # assessor-supplied — NOT OCR-derived
        }
    )
    updated = item.model_copy(
        update={
            "payload": updated_payload,
            "review_status": ReviewStatus.CONFIRMED,
        }
    )
    store.update_item(updated)
    logger.info(
        "topology confirm item=%s engagement=%s status=%s nodes=%d edges=%d",
        updated.id,
        engagement_id,
        updated_payload.status,
        len(nodes),
        len(edges),
    )
    return updated
