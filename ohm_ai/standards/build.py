"""Deterministic, idempotent seeds->SQLite build for the standards catalog (D-08).

Pipeline (RESEARCH Pattern 3):
    1. parse YAML catalog seeds (``yaml.safe_load`` ONLY) + the crosswalk CSV
    2. validate every row through the SQLModel/Pydantic class (Pattern 1)
    3. GATE every CSF id referenced in catalog + crosswalk against the allow-list (D-10)
    4. drop & recreate tables, insert rows in a stable sort order, no embedded timestamps
    5. write per-dataset ``DatasetVersion`` rows (D-09)

Determinism (D-08, RESEARCH Pitfall 4): rows are sorted by stable keys before insert,
no build timestamp is stored in any catalog/edge row, and the seed hash is content-based.
Two clean builds from identical seeds therefore produce content-identical SQLite.

Local-first: pure filesystem + SQLite. NO network, NO LLM anywhere in this module.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import yaml
from sqlmodel import Session, SQLModel, create_engine

from ohm_ai.standards.allowlist import gate_csf_ids, load_csf_allowlist
from ohm_ai.standards.models import CrosswalkEdge, DatasetVersion, Relationship, Requirement

# Package-relative defaults so `ohm-standards build` works from any cwd.
_PKG_DATA = Path(__file__).resolve().parent / "data"
DEFAULT_DB_PATH = _PKG_DATA / "catalog.db"
DEFAULT_SEED_DIR = _PKG_DATA / "seeds"
DEFAULT_ALLOWLIST_PATH = _PKG_DATA / "reference" / "csf_2_0_allowlist.json"

CATALOG_DATASET_VERSION = "0.1.0"
CROSSWALK_DATASET_VERSION = "0.1.0"

# YAML catalog seed files (the crosswalk is CSV, handled separately).
_CATALOG_SEED_FILES = (
    "nist_csf_2_0.yaml",
    "nist_sp_800_53_r5.yaml",
)


def _seed_hash(seed_dir: Path, allowlist_path: Path) -> str:
    """Content hash of all seed inputs + allow-list (deterministic provenance)."""
    h = hashlib.sha256()
    inputs = [seed_dir / name for name in _CATALOG_SEED_FILES]
    inputs.append(seed_dir / "crosswalk.csv")
    inputs.append(allowlist_path)
    for p in sorted(inputs, key=lambda x: x.name):
        h.update(p.name.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _default_source_ref(framework: str, control_id: str) -> str:
    """Public NIST citation when a seed row omits an explicit ``source_ref``.

    All catalog content is NIST public-domain (ADR-001), so every record can cite its
    public source. CSF rows default to the CSF 2.0 element id; 800-53 rows to the §control.
    """
    if framework == "CSF":
        return f"NIST CSF 2.0 {control_id}"
    if framework == "SP800-53":
        return f"NIST SP 800-53 Rev 5 §{control_id}"
    return f"NIST {framework} {control_id}"


def _parse_requirements(seed_dir: Path) -> list[Requirement]:
    """Parse + validate every catalog YAML seed into Requirement rows."""
    rows: list[Requirement] = []
    for name in _CATALOG_SEED_FILES:
        path = seed_dir / name
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))  # safe_load ONLY (security gate)
        framework = doc["framework"]
        edition = doc["edition"]
        for rec in doc.get("requirements", []):
            rows.append(
                Requirement(
                    control_id=rec["control_id"],
                    framework=framework,
                    part=rec["part"],
                    edition=edition,
                    rubric=rec.get("rubric", ""),
                    source_ref=rec.get("source_ref") or _default_source_ref(
                        framework, rec["control_id"]
                    ),
                    cross_refs=list(rec.get("cross_refs", [])),
                    function=rec.get("function"),
                    category=rec.get("category"),
                    control_family=rec.get("control_family"),
                    baseline=rec.get("baseline"),
                    ot_overlay=bool(rec.get("ot_overlay", False)),
                    ot_tailoring=rec.get("ot_tailoring"),
                )
            )
    return rows


def _parse_crosswalk(seed_dir: Path) -> list[CrosswalkEdge]:
    """Parse + validate the crosswalk CSV into CrosswalkEdge rows."""
    rows: list[CrosswalkEdge] = []
    path = seed_dir / "crosswalk.csv"
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for rec in reader:
            rows.append(
                CrosswalkEdge(
                    source_id=rec["source_id"],
                    source_framework=rec["source_framework"],
                    target_id=rec["target_id"],
                    target_framework=rec["target_framework"],
                    relationship=Relationship(rec["relationship"]),
                    rationale=rec["rationale"],
                    source=rec["source"],
                    source_doc_version=rec["source_doc_version"],
                    bridged_from_1_1=str(rec["bridged_from_1_1"]).strip().lower() == "true",
                    target_doc_version=rec.get("target_doc_version", "Rev 5"),
                )
            )
    return rows


def _referenced_csf_ids(
    requirements: list[Requirement], edges: list[CrosswalkEdge]
) -> set[str]:
    """Every CSF id referenced anywhere (catalog CSF records + crosswalk CSF endpoints)."""
    ids: set[str] = set()
    for r in requirements:
        if r.framework == "CSF":
            ids.add(r.control_id)
    for e in edges:
        if e.source_framework == "CSF":
            ids.add(e.source_id)
        if e.target_framework == "CSF":
            ids.add(e.target_id)
    return ids


def build(
    db_path: str | Path = DEFAULT_DB_PATH,
    seed_dir: str | Path = DEFAULT_SEED_DIR,
    allowlist_path: str | Path = DEFAULT_ALLOWLIST_PATH,
) -> None:
    """Materialize the SQLite catalog from seeds, with the load-time allow-list gate.

    Drops+recreates all tables (idempotent), validates seeds, gates every referenced
    CSF id (D-10), inserts rows in a stable sort order with no timestamps (D-08), and
    records DatasetVersion rows (D-09).

    Raises:
        ValueError: if any referenced CSF id is outside the allow-list, or GOVERN is
            absent from the allow-list.
    """
    db_path = Path(db_path)
    seed_dir = Path(seed_dir)
    allowlist_path = Path(allowlist_path)

    requirements = _parse_requirements(seed_dir)
    edges = _parse_crosswalk(seed_dir)

    # --- D-10 load-time gate: every referenced CSF id must be in the allow-list. ---
    allowlist = load_csf_allowlist(allowlist_path)
    gate_csf_ids(_referenced_csf_ids(requirements, edges), allowlist)

    # --- Stable sort order (D-08 determinism). No timestamps embedded in rows. ---
    requirements.sort(key=lambda r: (r.framework, r.control_id))
    edges.sort(key=lambda e: (e.source_id, e.target_id, e.relationship.value))

    seed_hash = _seed_hash(seed_dir, allowlist_path)
    versions = [
        DatasetVersion(
            dataset="catalog",
            version=CATALOG_DATASET_VERSION,
            built_from_seed_hash=seed_hash,
        ),
        DatasetVersion(
            dataset="crosswalk",
            version=CROSSWALK_DATASET_VERSION,
            built_from_seed_hash=seed_hash,
        ),
    ]

    # --- Drop & recreate tables (idempotent rebuild). ---
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}")
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        for row in requirements:
            session.add(row)
        for row in edges:
            session.add(row)
        for row in versions:
            session.add(row)
        session.commit()
    engine.dispose()


def main() -> None:
    """Console entry point for ``ohm-standards`` (built via [project.scripts])."""
    import argparse

    parser = argparse.ArgumentParser(prog="ohm-standards")
    sub = parser.add_subparsers(dest="command", required=True)
    build_p = sub.add_parser("build", help="materialize catalog.db from git-tracked seeds")
    build_p.add_argument("--db", default=str(DEFAULT_DB_PATH))
    build_p.add_argument("--seeds", default=str(DEFAULT_SEED_DIR))
    build_p.add_argument("--allowlist", default=str(DEFAULT_ALLOWLIST_PATH))

    args = parser.parse_args()
    if args.command == "build":
        build(db_path=args.db, seed_dir=args.seeds, allowlist_path=args.allowlist)
        print(f"Built standards catalog -> {args.db}")
