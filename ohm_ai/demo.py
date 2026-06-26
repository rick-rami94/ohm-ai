"""Offline, key-free demo of the Ohm AI deterministic core (``python -m ohm_ai.demo``).

Runs the whole deterministic spine end-to-end with NO LLM, NO network, and NO API key:

1. Build the NIST standards catalog (CSF 2.0 + SP 800-53 Rev 5) from the shipped seeds.
2. Ingest synthetic OT site evidence for a fictional water utility ("Cascade Falls Water
   Treatment Plant") through the real Phase-2 evidence pipeline — asset inventory + the
   IT/OT boundary firewall ACL — into the normalized internal model.
3. Project a few CSF 2.0 outcomes onto their NIST SP 800-53 controls via the deterministic
   crosswalk (the "defensible, traceable mapping" the assessment is built on).

Everything runs in a throwaway temp directory; nothing is written outside it. The sample
data is entirely fictional and contains no secrets — safe to run anywhere.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from ohm_ai.evidence.ingest import ingest_file
from ohm_ai.evidence.model import Asset, FirewallRuleIR
from ohm_ai.evidence.parsers.assets import parse_assets
from ohm_ai.evidence.parsers.firewall.ir import parse_firewall
from ohm_ai.evidence.registry import register_parser
from ohm_ai.standards.build import DEFAULT_ALLOWLIST_PATH, DEFAULT_SEED_DIR, build
from ohm_ai.standards.catalog import list_by_framework
from ohm_ai.standards.crosswalk import to_800_53

_DEMO_DATA = Path(__file__).resolve().parent / "demo_data"
_SITE = "Cascade Falls Water Treatment Plant"

# CSF subcategories to project onto 800-53 — the network-segmentation / access story.
_PROJECT_CSF = ["PR.IR-01", "PR.AA-01", "ID.AM-03", "DE.CM-01"]


def _rule(title: str) -> None:
    print(f"\n{'─' * 70}\n {title}\n{'─' * 70}")


def _build_catalog(db_path: Path) -> None:
    _rule("1. NIST standards catalog (deterministic build, no network)")
    build(db_path=db_path, seed_dir=DEFAULT_SEED_DIR, allowlist_path=DEFAULT_ALLOWLIST_PATH)
    csf = list_by_framework("CSF", db_path=db_path)
    controls = list_by_framework("SP800-53", db_path=db_path)
    ot = [c for c in controls if c.ot_overlay]
    print(f"  CSF 2.0 subcategories : {len(csf)}")
    print(f"  SP 800-53 controls    : {len(controls)}  ({len(ot)} with the 800-82 OT overlay)")
    families = sorted({c.control_family for c in controls if c.control_family})
    print(f"  800-53 families       : {', '.join(families)}")


def _ingest_evidence(root: Path) -> None:
    _rule(f"2. Evidence intake — {_SITE} (synthetic, fictional)")
    engagement = "demo-cascade-falls"

    # Register the parser slices the demo uses (idempotent; robust if the registry was reset).
    register_parser("asset_inventory", parse_assets)
    register_parser("firewall_config", parse_firewall)

    assets = ingest_file(
        engagement, root, _DEMO_DATA / "cascade_falls_assets.csv", "cascade_falls_assets.csv"
    )
    asset_items = [i for i in assets if isinstance(i.payload, Asset)]
    by_zone: dict[str, int] = {}
    for it in asset_items:
        by_zone[it.payload.zone or "(unzoned)"] = by_zone.get(it.payload.zone or "(unzoned)", 0) + 1
    print(f"  Asset inventory  : {len(asset_items)} assets normalized")
    for zone, n in sorted(by_zone.items()):
        print(f"      {zone:<22} {n}")

    fw = ingest_file(
        engagement, root, _DEMO_DATA / "cascade_falls_firewall.cfg", "cascade_falls_firewall.cfg"
    )
    rules = [i for i in fw if isinstance(i.payload, FirewallRuleIR)]
    permits = sum(1 for r in rules if r.payload.action == "permit")
    denies = sum(1 for r in rules if r.payload.action == "deny")
    implicit = sum(1 for r in rules if r.payload.is_implicit)
    vendor = rules[0].payload.vendor if rules else "n/a"
    print(
        f"  Firewall ACL     : {len(rules)} rules parsed (vendor={vendor}; "
        f"{permits} permit / {denies} deny; {implicit} implicit-deny) — order preserved"
    )


def _project_crosswalk(db_path: Path) -> None:
    _rule("3. CSF 2.0 -> NIST SP 800-53 crosswalk (deterministic, not an LLM)")
    for csf_id in _PROJECT_CSF:
        edges = to_800_53(csf_id, db_path=db_path)
        if not edges:
            continue
        targets = ", ".join(f"{e.target_id} ({e.relationship.value})" for e in edges)
        print(f"  {csf_id:<10} ->  {targets}")


def main() -> None:
    print(f"\nOhm AI — offline deterministic-core demo  ·  site: {_SITE}")
    with tempfile.TemporaryDirectory(prefix="ohm-ai-demo-") as tmp:
        root = Path(tmp)
        db_path = root / "catalog.db"
        _build_catalog(db_path)
        _ingest_evidence(root)
        _project_crosswalk(db_path)
    _rule("Done")
    print("  No LLM, no network, no API key. Client data never leaves the machine.")
    print("  (The grounded multi-agent assessment over this evidence lands in Phase 4.)\n")


if __name__ == "__main__":
    main()
