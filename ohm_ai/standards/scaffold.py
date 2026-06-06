"""62443 ID/structure-skeleton scaffolder (Plan 01-03, decision D-02).

The COPYRIGHT-SAFE half of the authoring split: this tool structures a *confirmed*
62443 ID list (provided by the assessor from their licensed copies — D-07) into
empty-rubric seed records. It NEVER invents IDs and NEVER writes rubric prose — the
assessor authors every ``rubric`` field by hand afterwards (D-02, Plan 01-03 Task 3).

Factual structure (IDs, part labels, SL applicability, maturity level, target SL) is
non-copyrightable and safe to ship; the paraphrased rubric prose is human-authored.
The tool ships ZERO verbatim 62443 text.

Local-first: pure filesystem + ``yaml.safe_dump``. No network, no LLM.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# Which framework-specific field slot each 62443 part must carry (D-03). The scaffolder
# guarantees the slot exists (possibly null) so downstream build + tests find it.
_FRAMEWORK_SLOT: dict[str, str] = {
    "62443-3-3": "sl_applicability",  # SL 1-4 applicability list
    "62443-3-2": "sl_t",  # target security level (SL-T)
    "62443-2-1": "maturity_level",  # maturity level
}

def scaffold(
    framework: str,
    edition: str,
    records: list[dict[str, Any]],
    out_path: str | Path,
) -> int:
    """Write an empty-rubric seed YAML for ``framework`` from a confirmed ID list.

    Args:
        framework: e.g. ``"62443-3-3"``, ``"62443-3-2"``, ``"62443-2-1"``.
        edition: edition string to stamp, e.g. ``"62443-3-3:2013"``.
        records: confirmed records. Each MUST have ``control_id`` and ``part``; may
            carry the framework-specific slot (``sl_applicability`` / ``sl_t`` /
            ``maturity_level``) and ``cross_refs``. Any ``rubric`` key is IGNORED —
            the scaffolder never writes rubric prose.
        out_path: destination YAML seed file.

    Returns:
        The number of records written (== ``len(records)``; the tool invents none).

    Raises:
        ValueError: if ``framework`` is unknown, or a record lacks ``control_id``/``part``,
            or duplicate ``control_id`` values are supplied.
    """
    if framework not in _FRAMEWORK_SLOT:
        raise ValueError(
            f"unknown 62443 framework {framework!r}; expected one of {sorted(_FRAMEWORK_SLOT)}"
        )

    slot = _FRAMEWORK_SLOT[framework]
    seen: set[str] = set()
    out_records: list[dict[str, Any]] = []

    for rec in records:
        control_id = rec.get("control_id")
        part = rec.get("part")
        if not control_id or not part:
            raise ValueError(f"record missing control_id/part: {rec!r}")
        if control_id in seen:
            raise ValueError(f"duplicate control_id {control_id!r} in confirmed list")
        seen.add(control_id)

        out: dict[str, Any] = {
            "control_id": control_id,
            "part": part,
            "cross_refs": list(rec.get("cross_refs", [])),
            # Framework-specific slot is always present (null if not supplied yet).
            slot: rec.get(slot),
            # ALWAYS empty — the assessor authors this by hand (D-02). Never auto-filled.
            "rubric": "",
        }
        out_records.append(out)

    doc = {"framework": framework, "edition": edition, "requirements": out_records}

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# IEC {framework} ({edition}) — ID/structure skeleton (ohm_ai.standards.scaffold).\n"
        f"# COPYRIGHT-SAFE (STD-02): every `rubric` is EMPTY for the assessor to author by hand.\n"
        f"# IDs + structure are confirmed by the assessor (D-07); the tool invents nothing\n"
        f"# and ships ZERO verbatim 62443 text.\n"
    )
    out_path.write_text(
        header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return len(out_records)


def main() -> None:
    """CLI: scaffold a 62443 seed from a confirmed-ID JSON/YAML input file.

    The input file is itself ``yaml.safe_load``-ed and must contain ``framework``,
    ``edition``, and a ``records`` list. This keeps the confirmed-ID list reviewable
    and git-trackable before it becomes a seed.
    """
    import argparse

    parser = argparse.ArgumentParser(prog="ohm-standards-scaffold")
    parser.add_argument("input", help="confirmed-ID YAML (framework, edition, records[])")
    parser.add_argument("out", help="destination seed YAML path")
    args = parser.parse_args()

    doc = yaml.safe_load(Path(args.input).read_text(encoding="utf-8"))  # safe_load ONLY
    n = scaffold(
        framework=doc["framework"],
        edition=doc["edition"],
        records=doc.get("records", []),
        out_path=args.out,
    )
    print(f"Scaffolded {n} empty-rubric {doc['framework']} records -> {args.out}")


if __name__ == "__main__":
    main()
