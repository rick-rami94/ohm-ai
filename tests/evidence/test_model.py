"""Tests for the keystone EvidenceItem model (EVID-09): round-trip, discrimination, validation."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from ohm_ai.evidence.model import (
    Asset,
    DocumentEvidence,
    EvidenceItem,
    FirewallRuleIR,
    Provenance,
    ReviewStatus,
    SourceSpan,
    TopologyDraft,
    VulnFinding,
)


def _provenance() -> Provenance:
    return Provenance(
        span=SourceSpan(source_file_id="sha256:deadbeef", row=1),
        parser="test-parser",
        parser_version="0.0.1",
        extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
    )


def _item(payload, evidence_type: str = "asset_inventory") -> EvidenceItem:
    return EvidenceItem(
        id="item-1",
        engagement_id="eng-A",
        evidence_type=evidence_type,
        payload=payload,
        provenance=_provenance(),
    )


PAYLOADS = [
    Asset(name="PLC-1", ip="10.0.0.1", asset_type="PLC", raw_row={"Name": "PLC-1"}),
    FirewallRuleIR(rule_index=0, vendor="cisco-ios", action="permit", raw_text="permit ip any any"),
    VulnFinding(name="CVE thing", severity="high", source_tool="nessus", raw={"x": 1}),
    DocumentEvidence(evidence_subtype="policy", text="Some policy text."),
    TopologyDraft(labels=["PLC-1", "HMI-2"]),
]


@pytest.mark.parametrize("payload", PAYLOADS, ids=lambda p: p.kind)
def test_evidence_item_round_trips(payload):
    """EVID-09: model_validate(model_dump()) == item for all 5 payload kinds."""
    item = _item(payload)
    restored = EvidenceItem.model_validate(item.model_dump())
    assert restored == item


def test_payload_union_discriminates_on_kind():
    """An Asset payload deserializes back to Asset, not FirewallRuleIR."""
    item = _item(Asset(name="X", raw_row={}))
    restored = EvidenceItem.model_validate(item.model_dump())
    assert isinstance(restored.payload, Asset)
    assert restored.payload.kind == "asset"


def test_engagement_id_required():
    """Constructing without engagement_id raises ValidationError (EVID-01)."""
    with pytest.raises(ValidationError):
        EvidenceItem(
            id="item-1",
            evidence_type="asset_inventory",
            payload=Asset(raw_row={}),
            provenance=_provenance(),
        )


def test_provenance_requires_source_file_id():
    """A SourceSpan without source_file_id raises ValidationError."""
    with pytest.raises(ValidationError):
        SourceSpan()  # type: ignore[call-arg]


def test_provenance_requires_parser_version():
    """Provenance without a parser_version raises ValidationError."""
    with pytest.raises(ValidationError):
        Provenance(
            span=SourceSpan(source_file_id="sha256:x"),
            parser="p",
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        )  # type: ignore[call-arg]


def test_empty_parser_version_rejected():
    """An empty-string parser_version is rejected (reproducibility requirement)."""
    with pytest.raises(ValidationError):
        Provenance(
            span=SourceSpan(source_file_id="sha256:x"),
            parser="p",
            parser_version="",
            extracted_at=datetime(2026, 6, 5, tzinfo=UTC),
        )


def test_default_review_status_unreviewed():
    item = _item(Asset(raw_row={}))
    assert item.review_status == ReviewStatus.UNREVIEWED


def test_review_status_enum_values():
    assert {s.value for s in ReviewStatus} == {
        "unreviewed",
        "corrected",
        "confirmed",
        "rejected",
    }
