# ADR-001: Re-base the standards layer from IEC 62443 to NIST-only

- **Status:** Accepted
- **Date:** 2026-06-25
- **Supersedes:** the 62443↔CSF crosswalk premise in Phase 1 plans 01-01..01-03 and the
  bring-your-own-licensed-copy / authored-rubric copyright posture.

## Context

Ohm AI was scoped around IEC 62443 (parts 3-2, 3-3, 2-1) plus NIST CSF 2.0, with a deliberate
"ship zero verbatim 62443 text + bring-your-own-licensed-copy + authored paraphrase rubric"
posture to stay clear of ISA's copyright (ISA prohibits redistribution and AI ingestion of the
62443 text). The hand-curated 62443↔CSF crosswalk and the authored rubric were flagged for a
legal read before any commercial ship.

Two new forces changed the calculus:

1. **The project is being published as a public GitHub portfolio piece** (rick-rami94, for the
   2026 job search), not kept as a private proprietary consulting moat.
2. **Publishing the authored 62443 rubric + curated crosswalk publicly** raises the exact
   copyright/derivative-work exposure the project was trying to defer — a worse position than
   internal-only use.

## Decision

Drop IEC 62443 entirely and re-base the standards layer on **NIST only** — all US-Government
public-domain works, freely publishable, no AI-ingestion ban, no legal read required:

| Role | Standard |
|------|----------|
| Cross-framework target (kept as-is) | **NIST CSF 2.0** (106 subcategories, already cataloged) |
| OT/ICS guidance (replaces 62443) | **NIST SP 800-82 Rev 3** — Guide to OT Security |
| Control catalog (the native control set) | **NIST SP 800-53 Rev 5** |
| Risk-assessment methodology (docs/framing only, not seeded as controls) | **NIST SP 800-30** |

- **800-82 Rev 3 expresses OT guidance as tailoring of 800-53 controls**, so it is modeled as an
  `ot_overlay` flag + authored `ot_tailoring` note on 800-53 rows — not a separate control set.
- The crosswalk changes from a hand-curated 62443↔CSF bridge to **CSF 2.0 ↔ NIST SP 800-53**,
  sourced from the **official, public-domain NIST OLIR / CSF 2.0 informative-reference mappings**
  (csrc.nist.gov) rather than hand-authored edges.

## Rationale

- **Removes the copyright/AI-ingestion ban and the proprietary-rubric legal risk entirely** —
  the whole "zero verbatim / BYO-licensed-copy" apparatus is retired.
- **Strengthens the defensibility story:** an officially-sourced, traceable NIST OLIR crosswalk is
  more credible than hand-authored edges — a better portfolio and consulting artifact.
- **NIST SP 800-82 Rev 3 is the recognized OT/ICS security guidance** and maps cleanly onto CSF
  2.0 and 800-53; it is the natural public-domain functional replacement for 62443 in an
  evidence-driven assessment tool.
- The existing CSF 2.0 catalog, the de-withdrawn allow-list gate, and the CSF 1.1→2.0 bridge
  mechanism are pure-NIST and carry over unchanged.

## Consequences

**Carries over:** `seeds/nist_csf_2_0.yaml`, `reference/csf_2_0_allowlist.json`, `allowlist.py`,
`test_allowlist_gate.py`, `test_build_determinism.py`, and the CSF 1.1→2.0 bridge mechanism. The
entire Phase 2 evidence pipeline is framework-neutral and unaffected. The RAG / grounding /
citation-verification / abstention / eval-gate machinery (Phase 4) is framework-neutral.

**Retired/replaced:** the three `62443_*.yaml` seeds; `scaffold.py` + its `ohm-standards-scaffold`
CLI + `test_scaffold.py` (the copyright-dodging authoring workflow is obsolete); the
`sl_applicability` / `sl_t` / `maturity_level` / `verbatim_source_ref` model fields; the
62443-directional crosswalk API (`to_62443`).

**Re-framed:** Phase 4 "Zones & Conduits Vertical Slice" → "Network Segmentation & Architecture
Vertical Slice", grounded in SP 800-82 Rev 3, mapped to CSF PR.IR / PR.AA / ID.AM-03 and the
800-53 SC-7 family. The phase's RAG/eval machinery is unchanged.

**Docs updated:** ROADMAP Overview + Phases 1/4/5/6, REQUIREMENTS (STD-01..04, ASMT/SCOR refs),
PROJECT.md, CLAUDE.md. Completed-phase summaries (01-01..01-03) are annotated as superseded by this
ADR rather than rewritten — history stays honest.

**Open follow-up:** confirm the exact NIST CSF 2.0 ↔ 800-53 OLIR artifact + column format before
regenerating `crosswalk.csv` with real data (code + tests land against fixture rows first).
