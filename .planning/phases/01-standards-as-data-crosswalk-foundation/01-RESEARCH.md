# Phase 1: Standards-as-Data + Crosswalk Foundation - Research

**Researched:** 2026-06-05
**Domain:** Local-first deterministic reference-data engineering (standards control catalog + cross-framework crosswalk) in Python / Pydantic v2 / SQLModel / SQLite. **NO LLM in this phase.**
**Confidence:** HIGH on the implementation stack and the CSF 2.0 machine-readable source (verified live against NIST endpoints this session). HIGH on the copyright posture. MEDIUM on crosswalk sourcing (the OLIR 62443→CSF reference targets CSF **1.1**, confirmed; no off-the-shelf 62443→CSF **2.0** structured mapping exists — bridging + hand-curation is required, exactly as CONTEXT predicted).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Author **all four frameworks fully** in Phase 1 (62443-3-3, -3-2, -2-1 rubric + full CSF 2.0 catalog).
- **D-02:** Tool scaffolds the ID/structure skeleton; **Rick authors the paraphrased rubric text.** Tool generates structural skeleton (every SR/RE ID, CSF subcategory ID, -3-2 zone/conduit requirement ID, -2-1 program-element ID) with empty rubric fields + metadata slots; Rick fills paraphrased prose. No AI-derived works from ISA/IEC 62443 IP.
- **D-03:** **Requirement-level records with rich metadata.** One record per requirement. Each carries: stable clause ID, framework + part + edition/version, cross-referenced clause IDs, and framework-specific fields — **SL 1–4 applicability** (-3-3), **function + category** (CSF), **maturity level** (-2-1).
- **D-04:** Genuine **human-in-the-loop authoring tasks**. Plans must mark those tasks `autonomous: false` and not fabricate rubric content.
- **D-05:** Seed crosswalk from **NIST OLIR** (62443-3-3→CSF) **+ ISAGCA**. **Bridge CSF 1.1→2.0** via NIST's official 1.1→2.0 informative-reference mapping where OLIR targets 1.1. **Hand-curate the -3-2 / -2-1 gaps** from Rick's expertise.
- **D-06:** **Record full provenance lineage per row; flag bridged rows.** Each row stores: `source` (OLIR / ISAGCA / assessor-authored), original target version, direct-2.0 vs **bridged-from-1.1**, and final `csf_version = 2.0`.
- **D-07:** **Rick provides/confirms the factual 62443 control-ID skeleton.** CSF 2.0 IDs come from NIST's public export. The tool scaffolds records from those ID sets.
- **D-08:** **Git-tracked seed files (Rick hand-authors) → deterministic build step → SQLite query layer.** Seeds are the diffable source of truth; SQLite is the queryable runtime, rebuildable from seeds at any time.
- **D-09:** **Versioned = per-record edition + dataset-level version.** Each record carries its framework edition/version; catalog dataset and crosswalk dataset each carry a bumpable version/semver.
- **D-10:** **CSF 2.0 ID allow-list enforced at load-time AND via a pytest gate.** Build/loader validates every CSF ID against the official NIST CSF 2.0 control list and **fails loudly** on stray/1.1 IDs; pytest gate asserts zero invalid IDs and that **GOVERN is present**.
- **D-11:** **Many-to-many, bidirectional.** Resolver answers both 62443→CSF and CSF→62443.
- **D-12:** **Two-state mapping: row present = mapped, absent = unknown.**
- **D-13:** **Typed relationship + authored rationale per edge** (equivalent / partial / related) alongside `source` + `csf_version` + bridge lineage.

### Claude's Discretion
- Seed-file concrete format (JSON vs CSV vs YAML) — pick what makes hand-authoring long rubric prose + structured metadata cleanest and most diff-friendly (lean JSON or YAML for prose-bearing records; CSV acceptable for the crosswalk edge table if it stays readable).
- SQLite schema/table layout, query-API signatures, deterministic build-step structure.
- Module layout — may follow architecture research's `standards/` layout adapted to seed-files→SQLite build.
- Exact pytest structure for the ID allow-list + crosswalk-resolver determinism tests.
- (Forward-compatible seam: a record-level metadata slot pointing at "verbatim source = user's licensed copy" may be added now — Claude's discretion.)

### Deferred Ideas (OUT OF SCOPE)
- **Bring-your-own licensed-62443-copy ingestion/retrieval wiring** — Phase 1 satisfies STD-02 only via "zero verbatim text + authored rubric." Actual BYO ingestion + RAG belongs to **Phase 4**.
- **Three-state mapping (mapped / no-equivalent / unmapped) + formal coverage report** — deferred (D-12 chose two-state).
- **Seeding SQLite as a standalone persisted store wired into the broader data model** — Phase 3 owns the full data-model + persistence; Phase 1 builds only the catalog/crosswalk SQLite needed to query.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| STD-01 | Represent in-scope control catalogs (62443-3-3, -3-2, -2-1, CSF 2.0) as structured data agents map findings against | Requirement-level record model (D-03) in SQLModel; per-framework seed files materialized into SQLite tables (see Architecture Patterns, Standard Stack). Skeleton facts (FR1–FR7/SR/RE, ZCR-1..7, SPE/maturity, CSF subcategory IDs) verified below so the scaffolder knows what IDs to generate. |
| STD-02 | 62443 via bring-your-own-licensed-copy; ship zero verbatim 62443 text; authored/paraphrased rubric | Copyright-Safe Boundary section: ship IDs + factual structure + Rick's paraphrase only. Scaffolder emits empty rubric fields (`autonomous:false` authoring tasks). Verbatim text never enters the repo. Optional `verbatim_source_ref` seam for Phase 4. |
| STD-03 | Versioned 62443↔CSF 2.0 crosswalk maintained as reference data, resolved in code (not the model) | Deterministic resolver pattern (pure dict/SQL lookup). Crosswalk sourcing verified: OLIR=CSF 1.1 (must bridge), ISAGCA=PDF-only (hand-transcribe), -3-2/-2-1 = Rick-authored. Per-row provenance + bridge lineage schema (D-06/D-13). |
| STD-04 | Each finding maps to native control IDs in BOTH frameworks wherever a crosswalk entry exists | Many-to-many bidirectional edge table; `to_csf()` / `to_62443()` resolver signatures (D-11). Two-state semantics (D-12). |
</phase_requirements>

## Summary

This is a **pure deterministic data-engineering phase** — no model, no inference, no RAG. The deliverable is (1) a versioned control catalog for four frameworks built from git-tracked seed files into a queryable SQLite runtime, and (2) a deterministic, bidirectional, provenance-rich 62443↔CSF 2.0 crosswalk resolved entirely in code. The hard parts are not the Python — Pydantic v2 + SQLModel + SQLite is a well-trodden, low-risk stack — they are **(a) sourcing the external reference data correctly** and **(b) not poisoning the CSF 2.0 allow-list with legacy 1.1 IDs.**

The single most important verified finding: **NIST's machine-readable CSF endpoint returns 185 subcategories, not 106.** The extra 79 are *withdrawn* CSF 1.1 subcategories that NIST retains in the same JSON tree for crosswalk continuity. The discriminator is a nested `withdraw_reason` child element. If the allow-list builder naively takes every `subcategory` element, it will **accept the exact 1.1 phantom IDs D-10 exists to reject** (e.g. `ID.GV-01`, `PR.AC-01`, `ID.BE-01`, `PR.IP-*`, `PR.PT-*`). Filtering out withdrawn elements yields exactly **106** clean CSF 2.0 subcategories (GV:31, ID:21, PR:22, DE:11, RS:13, RC:8). This is the load-bearing detail of the whole phase.

The second verified finding: **there is no off-the-shelf structured 62443→CSF 2.0 crosswalk.** NIST OLIR reference 101 (ANSI/ISA-62443-3-3:2013 → CSF) targets **CSF 1.1**, and ISAGCA publishes only PDFs (no structured 62443↔CSF 2.0 file). So the crosswalk pipeline must: take OLIR 1.1 mappings → bridge through NIST's official CSF 1.1→2.0 transition mapping → and hand-curate everything for -3-2 and -2-1 from Rick's expertise. CONTEXT's D-05/D-06 already specified exactly this; research confirms it is mandatory, not optional.

**Primary recommendation:** Build `standards/` as a seed-files→SQLite pipeline with: (1) **YAML** seed files for the prose-bearing catalog records and a **CSV** seed for the crosswalk edge table; (2) Pydantic v2 models as the single validation schema for seeds, loaded into SQLModel/SQLite; (3) a **load-time allow-list built from the de-withdrawn 106-ID CSF 2.0 set**, enforced on both catalog and crosswalk; (4) a deterministic, idempotent `build` command (drop-and-rebuild SQLite from seeds); (5) a pure-Python crosswalk resolver (`to_csf`/`to_62443`) that does dict/SQL lookups only; (6) a pytest suite asserting the allow-list gate (GOVERN present, zero withdrawn/1.1 IDs), rebuild determinism, and resolver bidirectionality.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Hand-authored reference data (rubric prose, crosswalk edges) | Git-tracked seed files (source of truth) | — | Diffable, auditable, human-editable; the provenance/version history lives in git (D-08). |
| Schema validation of seeds | Application / build layer (Pydantic v2) | — | Validate prose-bearing + structured records before they ever reach SQLite; one schema for seed and DB row. |
| Queryable runtime catalog + crosswalk | Database / Storage (SQLite via SQLModel) | — | Single queryable surface every later phase reads; rebuildable from seeds (D-08). |
| CSF 2.0 ID allow-list enforcement | Build/load layer (load-time) + Test layer (pytest gate) | — | Belt-and-suspenders per D-10 — fail the build AND fail CI. |
| Crosswalk resolution (62443↔CSF) | Application code (deterministic resolver) | — | **Never** an LLM (Anti-Pattern 1). Pure lookup over the edge table. |
| External data acquisition (CSF JSON, OLIR, transition map) | One-time offline build-time fetch (NOT runtime) | — | Download/curate once, version the result, ship the seed — not a runtime dependency. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `pydantic` | 2.13.4 | Validation schema for seed records (catalog + crosswalk edges); typed enums for relationship/SL/maturity | Project-mandated (CLAUDE.md). v2 is current; `model_validator`/`field_validator` give the load-time gates. [VERIFIED: PyPI registry, released 2026-05-06] |
| `sqlmodel` | 0.0.38 | Pydantic+SQLAlchemy ORM over SQLite; same model class for validation and persistence | Project-mandated (CLAUDE.md). Lets one class be both the Pydantic seed schema and the SQLite table row. [VERIFIED: PyPI registry, released 2026-04-02] |
| `sqlite3` | stdlib (engine 3.43.2 on this machine) | Embedded queryable runtime store | Zero-ops, single-file, local-first; rebuildable from seeds (D-08). [VERIFIED: `sqlite3 --version` on host] |
| `pytest` | 9.0.3 | Allow-list gate, rebuild-determinism, resolver tests | Project-mandated (CLAUDE.md). [VERIFIED: PyPI 9.0.3; host has 9.0.2] |
| `uv` | 0.10.8 (host) | Env + dependency + lockfile management | Project-mandated (CLAUDE.md). [VERIFIED: `uv --version` on host] |
| `ruff` | 0.15.16 | Lint + format | Project-mandated (CLAUDE.md). Run via `uv run ruff`. [VERIFIED: PyPI registry, released 2026-06-04] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `PyYAML` | 6.x | Parse YAML catalog seed files | If YAML is chosen for prose-bearing seeds (recommended — see Seed Format Decision). [ASSUMED — confirm exact version + slopcheck at install] |
| `ruamel.yaml` | 0.18.x | Round-trip YAML preserving comments/ordering | Only if you want the scaffolder to *write* seed files programmatically and keep them human-diff-friendly. Otherwise PyYAML read-only is enough. [ASSUMED] |
| `pydantic-settings` | 2.14.1 | Typed config (dataset version, paths) if a config object is wanted | Optional — a plain constant module is sufficient for Phase 1. [VERIFIED: PyPI registry, released 2026-05-08] |
| stdlib `csv` | stdlib | Parse the crosswalk edge CSV seed | No dependency needed; the edge table is flat tabular data. [VERIFIED: stdlib] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| SQLModel | Raw SQLAlchemy 2.0 + separate Pydantic models | More boilerplate, two schemas to keep in sync. SQLModel's one-class approach is the project pick and fits a small fixed schema. |
| YAML seeds | JSON seeds | JSON is stricter and tooling-friendly but worse for long hand-authored prose (no block scalars, no comments, noisy diffs on multi-line rubric text). YAML block scalars (`\|`) are far cleaner for rubric authoring. |
| CSV crosswalk seed | JSON/YAML crosswalk seed | CSV is the most diff-friendly and review-friendly for a flat edge list (Rick can edit in a spreadsheet), but enforce a fixed header and quote rationale text. Acceptable per D-13/discretion; switch to YAML only if rationale prose gets long. |
| SQLite materialization | Query the seeds directly in memory | Seeds-only would skip the build step, but D-08 explicitly mandates SQLite as the queryable runtime so later phases have one stable surface. |

**Installation:**
```bash
# project already standardized on uv (CLAUDE.md)
uv add pydantic sqlmodel pytest pyyaml
uv add --dev ruff pytest
# pydantic-settings only if a typed config object is used:
# uv add pydantic-settings
```

**Version verification:** pydantic 2.13.4, sqlmodel 0.0.38, pydantic-settings 2.14.1, pytest 9.0.3, ruff 0.15.16 all verified against the PyPI JSON API this session (release dates 2026-04 to 2026-06). `sqlite3` is stdlib; host engine is 3.43.2. `PyYAML`/`ruamel.yaml` versions are `[ASSUMED]` — confirm at install and re-run slopcheck.

## Package Legitimacy Audit

slopcheck 0.6.1 was available and run (`slopcheck scan` over a pinned requirements file).

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| pydantic | PyPI | 8+ yrs | very high | github.com/pydantic/pydantic | [OK] | Approved (project-mandated) |
| sqlmodel | PyPI | 5+ yrs | high | github.com/fastapi/sqlmodel | [OK] | Approved (project-mandated) |
| pydantic-settings | PyPI | 3+ yrs | very high | github.com/pydantic/pydantic-settings | [OK] | Approved (optional) |
| pytest | PyPI | 15+ yrs | very high | github.com/pytest-dev/pytest | [OK] | Approved (project-mandated) |
| ruff | PyPI | 3+ yrs | very high | github.com/astral-sh/ruff | [OK] | Approved (project-mandated) |
| PyYAML | PyPI | 15+ yrs | very high | github.com/yaml/pyyaml | not yet scanned | Approved-pending — scan at install; well-known package |
| ruamel.yaml | PyPI | 10+ yrs | high | sourceforge/bitbucket (sourcehut) | not yet scanned | Optional; scan if used |

**Packages removed due to slopcheck [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** none.

All five scanned packages returned `[OK]` and are the project's own CLAUDE.md-mandated stack (authoritative source), so they carry `[VERIFIED: PyPI registry]`. `PyYAML`/`ruamel.yaml` are tagged `[ASSUMED]` pending a scan at install time (both are long-established, ubiquitous packages — low risk, but follow the gate).

## Architecture Patterns

### System Architecture Diagram

```
   ┌─────────────────────────────────────────────────────────────────┐
   │  EXTERNAL SOURCES (one-time, build-time, NOT runtime deps)        │
   │   • NIST CSF 2.0 JSON   (csrc.nist.gov .../json/csf/elements)      │
   │   • NIST OLIR ref 101   (62443-3-3 → CSF 1.1)                      │
   │   • NIST CSF 1.1→2.0    transition/change-analysis mapping         │
   │   • ISAGCA PDFs         (hand-transcribed; CSF version varies)     │
   │   • Rick's licensed 62443 copies (ID lists only — no text copied)  │
   └───────────────┬──────────────────────────────────┬───────────────┘
                   │ (curated once)                    │ (Rick authors)
                   ▼                                   ▼
   ┌───────────────────────────────┐   ┌───────────────────────────────┐
   │  GIT-TRACKED SEED FILES        │   │  ALLOW-LIST SEED               │
   │  (source of truth, diffable)   │   │  csf_2_0_allowlist.json        │
   │  • 62443_3_3.yaml (SR/RE skel) │   │  (106 clean subcategory IDs,   │
   │  • 62443_3_2.yaml (ZCR skel)   │   │   de-withdrawn from NIST JSON) │
   │  • 62443_2_1.yaml (SPE skel)   │   └───────────────┬───────────────┘
   │  • nist_csf_2_0.yaml (catalog) │                   │
   │  • crosswalk.csv (edges)       │                   │
   └───────────────┬───────────────┘                   │
                   │                                    │
                   ▼     deterministic `build` command  │
   ┌───────────────────────────────────────────────────┴───────────────┐
   │  BUILD / LOAD STEP                                                  │
   │   1. parse seeds → 2. validate via Pydantic v2 →                    │
   │   3. GATE: every CSF id (catalog + crosswalk) ∈ allow-list          │
   │      (fail loudly on stray / withdrawn / 1.1 id; assert GOVERN)     │
   │   4. drop & rebuild SQLite tables (idempotent)                      │
   └───────────────────────────────┬───────────────────────────────────┘
                                    ▼
   ┌───────────────────────────────────────────────────────────────────┐
   │  SQLite RUNTIME (single queryable surface; rebuildable any time)    │
   │   tables: requirement, crosswalk_edge, dataset_version             │
   └───────────────┬───────────────────────────────────┬───────────────┘
                   │  catalog query API                 │  crosswalk resolver
                   ▼                                     ▼
        get_requirement(id) / list(framework)   to_csf(id)->list[Edge]
                                                 to_62443(id)->list[Edge]
                   │                                     │
                   ▼                                     ▼
          ┌─────────────────────────────────────────────────────┐
          │  CONSUMED BY LATER PHASES (agents emit findings →     │
          │  resolver projects across frameworks; deterministic) │
          └─────────────────────────────────────────────────────┘
```

### Recommended Project Structure
```
ohm_ai/
└── standards/
    ├── __init__.py
    ├── models.py            # Pydantic v2 / SQLModel: Requirement, CrosswalkEdge, DatasetVersion + enums
    ├── allowlist.py         # load 106-id CSF 2.0 allow-list; validate_csf_id(); GOVERN assertion
    ├── build.py             # deterministic seeds→SQLite build (idempotent drop+rebuild)
    ├── catalog.py           # query API over SQLite (get_requirement, list_by_framework, ...)
    ├── crosswalk.py         # deterministic resolver: to_csf(), to_62443()
    ├── scaffold.py          # generate ID/structure skeleton seed files (empty rubric fields) — D-02
    └── data/
        ├── seeds/
        │   ├── 62443_3_3.yaml       # SR/RE skeleton + Rick's rubric prose + SL1-4 applicability
        │   ├── 62443_3_2.yaml       # ZCR skeleton + rubric + zone/conduit/SL-T fields
        │   ├── 62443_2_1.yaml       # SPE skeleton + rubric + maturity-level fields
        │   ├── nist_csf_2_0.yaml    # CSF 2.0 catalog (public-domain text OK)
        │   └── crosswalk.csv        # edge table: native_id, csf_id, relationship, rationale, source, lineage
        ├── reference/
        │   └── csf_2_0_allowlist.json   # 106 clean ids, derived + committed (provenance noted)
        └── catalog.db                  # built artifact (consider .gitignore; rebuildable)
tests/
└── standards/
    ├── test_allowlist_gate.py    # GOVERN present; zero withdrawn/1.1 ids; count==106
    ├── test_build_determinism.py # rebuild twice → identical content hash
    ├── test_crosswalk.py         # bidirectionality, provenance present, many-to-many
    └── test_catalog.py           # records queryable; required metadata populated
```

### Pattern 1: Single Pydantic/SQLModel class as both seed-schema and DB-row
**What:** Define `Requirement` and `CrosswalkEdge` once as SQLModel classes (which are Pydantic v2 models). Validate parsed seed dicts into them, then `session.add()` the same instances.
**When to use:** Whenever seed data and persisted data share a shape (they do here). Avoids drift between a validation schema and a table schema.
**Example:**
```python
# Source: SQLModel docs pattern (https://sqlmodel.tiangolo.com/) — adapt; verify exact API at build
from enum import Enum
from sqlmodel import SQLModel, Field
from pydantic import field_validator

class Relationship(str, Enum):
    equivalent = "equivalent"
    partial = "partial"
    related = "related"

class CrosswalkEdge(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    native_id: str = Field(index=True)        # e.g. "SR 1.1" or "ZCR 5"
    native_framework: str                      # "62443-3-3" | "62443-3-2" | "62443-2-1"
    csf_id: str = Field(index=True)            # e.g. "PR.AA-01"
    relationship: Relationship
    rationale: str
    source: str                                # "OLIR" | "ISAGCA" | "assessor-authored"
    original_target_version: str               # "CSF 1.1" | "CSF 2.0"
    bridged_from_1_1: bool                     # D-06 lineage flag
    csf_version: str = "2.0"
```

### Pattern 2: Load-time allow-list gate (D-10)
**What:** Build the allow-list once from the de-withdrawn NIST set; on every build, assert every CSF ID referenced anywhere (catalog + crosswalk) is in it, and that GOVERN exists. Raise on violation — do not warn-and-continue.
**When to use:** Always, in `build.py`, before committing rows to SQLite.
**Example:**
```python
# Source: derived from verified NIST CSF JSON structure (this session)
ALLOWLIST: set[str] = load_csf_2_0_allowlist()   # exactly 106 ids

def gate_csf_ids(referenced_ids: set[str]) -> None:
    stray = referenced_ids - ALLOWLIST
    if stray:
        raise ValueError(f"Non-CSF-2.0 subcategory IDs referenced: {sorted(stray)}")
    if not any(i.startswith("GV.") for i in ALLOWLIST):
        raise ValueError("GOVERN function missing from allow-list — wrong/withdrawn export")
```

### Pattern 3: Deterministic, idempotent build
**What:** `build.py` drops and recreates the SQLite tables from seeds on every run, in a stable sort order, so two builds from identical seeds produce byte-identical (or content-hash-identical) databases.
**When to use:** The mandated D-08 build step; enables the rebuild-determinism test.
**Anti-pattern avoided:** Incremental "upsert" loaders that leave stale rows — non-reproducible (Pitfall 9).

### Anti-Patterns to Avoid
- **LLM-resolved crosswalk** (Architecture Anti-Pattern 1 / CONTEXT): the resolver is a pure lookup. No model is permitted in this phase at all.
- **Taking every `subcategory` element from the NIST JSON** (the trap): includes 79 withdrawn 1.1 IDs. Always filter `withdraw_reason`.
- **Shipping verbatim 62443 text** (Pitfall 2 / STD-02): rubric fields are Rick's paraphrase only; scaffolder leaves them empty for him to author.
- **Storing crosswalk as a one-directional dict** (`62443→CSF` only): D-11 requires bidirectional. Use a queryable edge table or build both indexes.
- **Mixing CSF 1.1 and 2.0 IDs in one catalog** (Pitfall 4): the catalog is 2.0-only; 1.1 IDs appear only as transient inputs inside the bridging step, never as stored catalog/crosswalk targets.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Seed validation | Custom dict-shape checks / asserts | Pydantic v2 models + validators | Typed enums (relationship, SL, maturity), clear error messages, one schema reused for DB rows. |
| ORM / persistence | Hand-written SQL `INSERT` strings | SQLModel over SQLite | Parameterized, typed, migration-friendly; same class as the validator. |
| CSF 2.0 control list | Re-typing 106 IDs by hand from a PDF | The verified NIST JSON endpoint, de-withdrawn programmatically | Hand-typing risks the exact 1.1/2.0 errors D-10 guards against; the endpoint is authoritative and machine-readable. |
| YAML/CSV parsing | Custom line parser | PyYAML / stdlib `csv` | Edge cases (quoting, multi-line block scalars, unicode) are solved. |
| Dataset versioning | Ad-hoc strings scattered in code | A `DatasetVersion` table/row + per-record `edition` field (D-09) | Surfaces in queries; feeds later run-manifest reproducibility. |

**Key insight:** The only thing worth writing by hand in this phase is **the reference data itself** (Rick's rubric + curated crosswalk edges) and **the de-withdrawal logic** for the CSF allow-list. Everything else is solved infrastructure.

## Copyright-Safe Boundary (STD-02 / Pitfall 2)

Concrete, verified posture for what is safe to ship:

| Artifact | Ship it? | Rationale |
|----------|----------|-----------|
| 62443 clause/requirement **identifiers** (SR 1.1, RE 1.1, ZCR 5, SPE IDs, FR numbers) | **Yes** | Short factual identifiers / numbering schemes are weak copyright subjects; they are structural facts. [CITED: PITFALLS.md §Pitfall 2; ISA copyright notice] |
| 62443 **factual structure** (FR1–FR7 categories, SL 1–4 columns, ZCR-1..7 workflow steps, -2-1 maturity-level scale) | **Yes** | Facts about the standard's organization, not its expressive prose. Verified from public secondary sources this session (see Skeleton facts below). |
| **Rick's own paraphrased rubric prose** (authored from expertise, not copied) | **Yes** | Original authored work; the cleanest legal posture (D-02). |
| **Verbatim 62443 clause text** | **No — never** | ISA explicitly prohibits redistribution and AI-ingestion of its IP. The repo, seeds, and built DB contain zero verbatim 62443 text. [CITED: PITFALLS.md §Pitfall 2] |
| NIST CSF 2.0 full text (subcategory statements) | **Yes** | NIST works are US public-domain; royalty-free worldwide reuse. The CSF catalog text may be stored verbatim. [CITED: nist.gov copyright statement; PITFALLS.md §Pitfall 2] |

**Forward-compatible seam (discretion):** add a nullable `verbatim_source_ref` field on the 62443 requirement records now (empty in Phase 1) so Phase 4's bring-your-own-licensed-copy retrieval can point a record at the assessor's local licensed text without a schema migration.

**Standing blocker (from STATE.md):** get a legal read on the authored 62443 rubric before shipping commercially. Plan should carry this as a non-code checkpoint, not a code task.

## Runtime State Inventory

> Greenfield phase. No prior runtime state exists, but the following persistence-shape decisions are load-bearing because later phases consume them and cannot retrofit cheaply.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — repo currently contains only `.planning/` + `CLAUDE.md`; no source tree, no DB. | Create fresh; no migration. |
| Live service config | None — no external services in this phase (no LLM, no server). | None. |
| OS-registered state | None. | None. |
| Secrets/env vars | None — no API keys, no network runtime deps. (External data is fetched once at build time, then committed as seeds/reference.) | None. |
| Build artifacts | `standards/data/catalog.db` is a generated artifact. Decide: `.gitignore` it (rebuildable from seeds, D-08) and treat seeds + allow-list JSON as the committed truth. | Add `catalog.db` to `.gitignore`; commit seeds + `csf_2_0_allowlist.json`. |

**Nothing found in 4 of 5 categories — verified by inspecting the working tree (`ls` showed only `.git`, `.planning`, `CLAUDE.md`).**

## Common Pitfalls

### Pitfall 1: Accepting withdrawn CSF 1.1 IDs into the allow-list (the phase-killer)
**What goes wrong:** The NIST JSON endpoint returns 185 subcategories; 79 are withdrawn 1.1 IDs (e.g. `ID.GV-01`, `PR.AC-01`, `ID.BE-*`, `PR.IP-*`, `PR.PT-*`, `PR.DS-03..08`, `DE.DP-*`, `RS.IM-*`, `RC.IM-*`). A naive builder takes all 185, and the allow-list then *passes* the exact 1.1 phantom IDs D-10 exists to catch.
**Why it happens:** Both current and withdrawn subcategories share `elementTypeIdentifier == "subcategory"`; the only difference is a nested child `withdraw_reason` element.
**How to avoid:** Build the allow-list by walking function→category→subcategory and **excluding any subcategory that has a `withdraw_reason` child.** Assert the result count is exactly **106** and the per-function counts are GV:31, ID:21, PR:22, DE:11, RS:13, RC:8. Commit the derived list with a provenance note (source URL + fetch date + "de-withdrawn").
**Warning signs:** allow-list size ≠ 106; presence of `ID.GV-*`, `PR.AC-*`, `PR.IP-*`, `PR.PT-*`, `ID.BE-*` (all 1.1); GOVERN missing.

### Pitfall 2: Assuming OLIR ref 101 gives a CSF 2.0 mapping
**What goes wrong:** Treating the OLIR 62443-3-3→CSF reference as a ready 2.0 crosswalk. It targets **CSF 1.1**. Loading its CSF IDs directly would inject 1.1 IDs into the crosswalk and trip the allow-list (or worse, silently mis-map).
**Why it happens:** The OLIR catalog conflates versions in casual reading; the 62443-3-3 references in NIST's own CSF 1.1 Core are 1.1-era.
**How to avoid:** Treat OLIR output as **CSF 1.1 input**, then bridge each 1.1 ID through NIST's official **CSF 1.1→2.0 transition/change-analysis mapping** to a 2.0 ID, recording `original_target_version="CSF 1.1"` and `bridged_from_1_1=true` (D-06). Where a 1.1 ID was split/merged, the bridge may be one-to-many — keep all resulting edges.
**Warning signs:** crosswalk rows whose `csf_id` is a withdrawn 1.1 ID; `bridged_from_1_1` never set true despite OLIR being a source.

### Pitfall 3: Expecting a machine-readable ISAGCA 62443↔CSF 2.0 file
**What goes wrong:** Planning a parser for an ISAGCA structured crosswalk. ISAGCA publishes **PDFs** (e.g. the 62443 Quick Start Guide; a 62443-4-1↔NIST SP 800-218 comparison) — not a structured 62443↔CSF 2.0 dataset.
**How to avoid:** Treat ISAGCA as a **cross-check / hand-transcription source**, not an automated feed. Budget assessor time to read the PDF and confirm/augment edges, recording `source="ISAGCA"`. Do not plan a scraper.

### Pitfall 4: Non-deterministic rebuild
**What goes wrong:** Builds produce DBs that differ run-to-run (dict ordering, timestamps, autoincrement gaps), breaking the rebuild-determinism guarantee D-08 implies.
**How to avoid:** Sort rows by stable keys before insert; avoid storing build timestamps inside the catalog rows; test by hashing a canonical dump (e.g. `ORDER BY` query → serialized) across two clean builds.

### Pitfall 5: One-directional crosswalk storage
**What goes wrong:** Storing `dict[native_id, list[csf_id]]` only — cannot answer CSF→62443 (STD-04 both directions, D-11).
**How to avoid:** Store edges as rows and query both directions via indexed `native_id` / `csf_id`, or build both in-memory indexes at load. Test both `to_csf()` and `to_62443()`.

## Code Examples

### Build the de-withdrawn CSF 2.0 allow-list from the NIST JSON
```python
# Source: VERIFIED live this session against
#   https://csrc.nist.gov/extensions/nudp/services/json/csf/elements
import json

def extract_csf_2_0_subcategories(doc: dict) -> list[str]:
    funcs = doc["response"]["elements"]            # 6 functions: GV, ID, PR, DE, RS, RC
    clean = []
    for f in funcs:
        for cat in f.get("elements", []):
            if cat.get("elementTypeIdentifier") != "category":
                continue
            for sub in cat.get("elements", []):
                if sub.get("elementTypeIdentifier") != "subcategory":
                    continue
                withdrawn = any(
                    ch.get("elementTypeIdentifier") == "withdraw_reason"
                    for ch in sub.get("elements", [])
                )
                if not withdrawn:
                    clean.append(sub["elementIdentifier"])
    return clean

# expected: len == 106; GV:31 ID:21 PR:22 DE:11 RS:13 RC:8; GOVERN (GV.*) present
```

### Deterministic bidirectional resolver
```python
# Source: derived from CONTEXT D-11..13; pure lookup, no model
from sqlmodel import Session, select

def to_csf(session: Session, native_id: str) -> list[CrosswalkEdge]:
    return list(session.exec(select(CrosswalkEdge).where(CrosswalkEdge.native_id == native_id)))

def to_62443(session: Session, csf_id: str) -> list[CrosswalkEdge]:
    return list(session.exec(select(CrosswalkEdge).where(CrosswalkEdge.csf_id == csf_id)))
```

## 62443 Structural Skeleton Facts (for the scaffolder — D-02/D-07)

Factual, non-copyrightable structure the ID-skeleton generator must produce (Rick confirms exact IDs from his licensed copies):

**62443-3-3:2013 (System Security Requirements):** Seven Foundational Requirements — FR1 Identification & Authentication Control (IAC), FR2 Use Control (UC), FR3 System Integrity (SI), FR4 Data Confidentiality (DC), FR5 Restricted Data Flow (RDF), FR6 Timely Response to Events (TRE), FR7 Resource Availability (RA). Each FR contains numbered **System Requirements (SR x.y)**, several of which have **Requirement Enhancements (RE x.y N)** that apply at higher Security Levels. Each SR/RE carries **SL 1–4 applicability**. (~51 SRs + ~50 REs — Rick to confirm exact counts/IDs.) [CITED: plcnext.help, teeptrak, scadaprotocols — secondary; Rick confirms against the standard]

**62443-3-2:2020 (Zones/Conduits risk assessment):** Workflow requirements **ZCR 1–7**: ZCR1 identify System under Consideration (SuC); ZCR2 initial high-level risk assessment; ZCR3 partition into zones & conduits; ZCR4 risk vs tolerable comparison; ZCR5 detailed risk assessment (sub-steps: threats, vulnerabilities, consequences, **determine target SL / SL-T**); ZCR6 document cybersecurity requirements/assumptions/constraints; ZCR7 asset-owner review & approval. Per-zone/conduit field: **SL-T (target security level)**. [CITED: ISA 62443-3-2 ToC PDF; novesh; cyberotsecure — secondary; Rick confirms]

**62443-2-1 Ed 2.0:2024 (asset-owner security program):** Restructured into **Security Program Elements (SPEs)**; requirements evaluated against a **defined maturity model** (maturity levels, e.g. Initial → Managed → … ). Eliminated ISMS duplication. Record field: **maturity level** per SPE requirement. [CITED: IEC webstore 62883; industrialcyber — secondary; Rick confirms exact SPE list + maturity scale]

**NIST CSF 2.0:** 6 functions (GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, RECOVER), 34 categories, **106 subcategories** — full authoritative list extracted this session (see allow-list code). Each record: function + category + subcategory ID + public-domain text. [VERIFIED: NIST CSF JSON endpoint, this session]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| CSF 1.1 (5 functions, 108 subcategories, Governance under IDENTIFY) | CSF 2.0 (6 functions incl. **GOVERN**, 106 subcategories) | Feb 2024 | The whole point of the allow-list (D-10). 1.1 IDs like `ID.GV-*` are withdrawn. [VERIFIED: NIST JSON + CSF 1.1→2.0 transition doc] |
| 62443-2-1:2010 (CSMS, no maturity model) | 62443-2-1 Ed 2.0:2024 (SPEs + maturity model) | 2024 | -2-1 records carry maturity level, not the old CSMS structure. [CITED: IEC webstore] |
| Embedding full standards text for RAG | Bring-your-own-licensed-copy + authored rubric for 62443; public-domain text only for CSF | Project decision | Drives the zero-verbatim posture (STD-02). |

**Deprecated/outdated:**
- The `?olirids=all` and `/download` CSF endpoints return **XLSX**, not JSON — do not use them for the catalog. Use `/extensions/nudp/services/json/csf/elements` for JSON.
- OLIR ref 101 is a **CSF 1.1** mapping; there is no published structured 62443→CSF 2.0 mapping as of this research.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `PyYAML` / `ruamel.yaml` are the right YAML libs (versions unverified, slopcheck not yet run on them) | Standard Stack | Low — both ubiquitous; scan at install per the gate. |
| A2 | 62443-3-3 has ~51 SRs + ~50 REs; exact SR/RE/ZCR/SPE ID lists from secondary sources | Skeleton Facts | Medium — Rick must confirm exact IDs from his licensed copies (this is explicitly a D-07 human task; the plan must gate on his confirmation, not on these secondary counts). |
| A3 | The CSF 1.1→2.0 bridge at `nist.gov/document/csf-11-csf-20-core-transition-changes` is sufficient to map every OLIR 1.1 CSF id to a 2.0 id | Crosswalk sourcing | Medium — some 1.1→2.0 mappings are many-to-one/one-to-many; a few may need Rick's judgment. Plan should treat bridged edges as assessor-reviewed. |
| A4 | ISAGCA has no machine-readable 62443↔CSF 2.0 file (only PDFs) as of this research | Pitfall 3 | Low-Medium — if a structured file surfaces, it's a bonus cross-check, not a blocker. |
| A5 | Editions in scope are 62443-3-3:2013, 62443-3-2:2020, 62443-2-1 Ed 2.0:2024, CSF 2.0 | Skeleton Facts | Low — Rick confirms against his licensed copies (D-09 / CONTEXT specifics). |

## Open Questions (RESOLVED)

> All three are planning questions disposed of by the Phase 1 plan set — none is an unresolved technical unknown blocking execution.

1. **Exact 62443 ID inventories (-3-3 SR/RE, -3-2 ZCR sub-IDs, -2-1 SPE IDs + maturity scale).**
   - What we know: the FR/SR/RE, ZCR-1..7, and SPE/maturity *structures* (above).
   - What's unclear: the precise, complete ID lists and counts — these live in the paywalled standards.
   - Recommendation: this is the D-07 human task. Plan a `autonomous:false` task where Rick supplies/confirms the ID skeleton; the scaffolder generates record stubs from his list, not from these secondary sources.
   - **RESOLVED:** handled by Plan 01-03 Task 2 (`autonomous:false` / `checkpoint:human-action` — Rick confirms the ID skeleton; executor forbidden from fabricating IDs).

2. **CSF 1.1→2.0 bridge completeness for the specific 62443-3-3 OLIR mappings.**
   - What we know: NIST publishes an official 1.1→2.0 change-analysis/transition mapping.
   - What's unclear: whether every 1.1 CSF id referenced by OLIR 101 maps cleanly to a single 2.0 id.
   - Recommendation: build the bridge as data; flag any 1.1 id with no clean 2.0 target for Rick's review (`source="assessor-authored"`, `bridged_from_1_1=true`).
   - **RESOLVED:** handled by Plan 01-04 Task 1 (build the bridge as data) + needs-review routing for unmapped 1.1 ids.

3. **Legal read on the authored rubric** (carried from STATE.md). Non-code checkpoint before commercial ship.
   - **RESOLVED:** handled by Plan 01-04 Task 4 (legal-read checkpoint gate).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.14.3 | — |
| uv | env/deps | ✓ | 0.10.8 | pip (not preferred) |
| pytest | validation gates | ✓ | 9.0.2 (host); 9.0.3 latest | — |
| sqlite3 | runtime store | ✓ | 3.43.2 (stdlib bundled) | — |
| ruff | lint/format | ✗ on PATH | 0.15.16 latest | run via `uv run ruff` (no global install needed) |
| Network (build-time only) | one-time fetch of CSF JSON / OLIR / transition map | ✓ (verified — endpoints reachable this session) | — | Commit fetched data as seeds; no runtime network dep |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** `ruff` not globally installed — use `uv run ruff` (project-managed); no action needed.

## Validation Architecture

> `workflow.nyquist_validation` is `true` in config → section included.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.x (host 9.0.2) |
| Config file | none yet — add `pyproject.toml [tool.pytest.ini_options]` in Wave 0 |
| Quick run command | `uv run pytest tests/standards -x -q` |
| Full suite command | `uv run pytest -q` |

### Phase Requirements → Test Map
| Req / Success Criterion | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SC1 / STD-01 | Catalog query returns structured records for all 4 frameworks with stable IDs + edition metadata | unit | `uv run pytest tests/standards/test_catalog.py -x` | ❌ Wave 0 |
| SC2 / STD-02 | Built artifact + seeds contain zero verbatim 62443 text; `verbatim_source_ref` seam present/empty | unit | `uv run pytest tests/standards/test_catalog.py::test_no_verbatim_62443 -x` | ❌ Wave 0 |
| SC3 / STD-03/04 | `to_csf()` / `to_62443()` deterministic, many-to-many, carry provenance (source, csf_version, bridge flag) | unit | `uv run pytest tests/standards/test_crosswalk.py -x` | ❌ Wave 0 |
| SC4 / D-10 | Every emitted CSF id ∈ 106-id allow-list; GOVERN present; zero withdrawn/1.1 ids; build fails on a planted stray id | unit | `uv run pytest tests/standards/test_allowlist_gate.py -x` | ❌ Wave 0 |
| D-08 | Two clean rebuilds from identical seeds produce content-identical SQLite | unit | `uv run pytest tests/standards/test_build_determinism.py -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/standards -x -q`
- **Per wave merge:** `uv run pytest -q`
- **Phase gate:** full suite green (esp. allow-list gate + rebuild determinism) before `/gsd:verify-work`.

### Wave 0 Gaps
- [ ] `pyproject.toml` `[tool.pytest.ini_options]` + `uv` dev deps (pytest, ruff)
- [ ] `tests/standards/conftest.py` — fixture that builds a temp SQLite from a small fixture seed set
- [ ] `tests/standards/test_allowlist_gate.py` — covers SC4 (count==106, GOVERN present, planted-stray-id raises)
- [ ] `tests/standards/test_crosswalk.py` — covers SC3 (bidirectional, provenance, many-to-many)
- [ ] `tests/standards/test_build_determinism.py` — covers D-08
- [ ] `tests/standards/test_catalog.py` — covers SC1/SC2 (records present; no-verbatim assertion)
- [ ] Committed fixture: a tiny `csf_2_0_allowlist.json` + a planted-bad-id seed for the negative test

### Determinism note
This phase has **no LLM**, so the hard nondeterminism of Pitfall 9 does not apply. Determinism here is purely about the build step: stable sort order, no embedded timestamps in rows, content-hash equality across rebuilds. That is fully achievable and must be tested.

## Security Domain

> `security_enforcement` not set in config → treated as enabled. This is a local, offline data phase with no auth, no network runtime, no user input surface — most ASVS categories are N/A.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface in this phase. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | Single-user local tool; no access boundary here. |
| V5 Input Validation | yes (mild) | Seed files are trusted, hand-authored input, but validate via Pydantic anyway; SQLModel parameterizes all queries (no string-built SQL). |
| V6 Cryptography | no | No secrets/crypto in this phase. |

### Known Threat Patterns for {Python / SQLite / file-seed pipeline}
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via hand-built queries | Tampering | Use SQLModel/SQLAlchemy parameterized queries only — never f-string SQL. |
| YAML deserialization RCE (`yaml.load`) | Tampering/Elevation | Use `yaml.safe_load` (never `yaml.load` without `SafeLoader`). |
| Supply-chain (hallucinated/typosquat dep) | Tampering | slopcheck gate at install (done for core stack — all [OK]); scan PyYAML before adding. |
| Accidental network egress | Info disclosure | External data fetched once at build time, then committed; no runtime network dependency (preserves local-first guarantee). |

## Sources

### Primary (HIGH confidence)
- NIST CSF 2.0 machine-readable JSON — `https://csrc.nist.gov/extensions/nudp/services/json/csf/elements` — **fetched and parsed live this session**: 6 functions, 34 categories, 185 subcategory elements of which 106 are current (non-withdrawn) and 79 carry `withdraw_reason`. Authoritative source of the allow-list.
- NIST CSF 1.1→2.0 transition/change-analysis mapping — `https://www.nist.gov/document/csf-11-csf-20-core-transition-changes` — the official bridge for D-05/D-06.
- CLAUDE.md §Technology Stack — Pydantic v2 + SQLModel/SQLite, uv, ruff, pytest (project-mandated).
- PyPI JSON API — verified versions: pydantic 2.13.4, sqlmodel 0.0.38, pydantic-settings 2.14.1, pytest 9.0.3, ruff 0.15.16.
- Host environment probes — Python 3.14.3, uv 0.10.8, pytest 9.0.2, sqlite3 3.43.2, slopcheck 0.6.1 (`[OK]` for all core packages).

### Secondary (MEDIUM confidence)
- NIST OLIR catalog (ref 101 = ANSI/ISA-62443-3-3:2013 → CSF, **targets CSF 1.1**) — `https://csrc.nist.gov/projects/olir/informative-reference-catalog/details?referenceId=101` (JS-rendered; version corroborated via CSF 1.1 Core references + search).
- NIST CSF 2.0 informative references (Excel downloads; no published 62443→CSF 2.0 mapping) — `https://www.nist.gov/cyberframework/informative-references`.
- ISAGCA resources (PDF crosswalks only; no structured 62443↔CSF 2.0 file) — `https://isagca.org/resources`.
- IEC 62443-2-1:2024 Ed 2.0 (SPEs + maturity model) — `https://webstore.iec.ch/en/publication/62883`; `https://industrialcyber.co/isa-iec-62443/iec-publishes-iec-62443-2-12024...`.
- 62443-3-2:2020 ZCR-1..7 / SL-T — ISA ToC PDF `https://www.isa.org/getmedia/4cfc5f8a-1f19-4e97-9382-c7d46e3b04a5/isa-62443-3-2-toc.pdf`; `https://novesh.com/blog/...`.
- 62443-3-3 FR1–FR7 / SR / RE structure — `https://engineer.plcnext.help/latest/IEC_FR_SR.htm`; `https://teeptrak.com/en/iec-62443-3-3-system-requirements-2026/`.

### Project research (consumed, not re-derived)
- `.planning/research/ARCHITECTURE.md` §Pattern 2, §Crosswalk Approach, §Suggested Build Order, §Anti-Patterns 1/5.
- `.planning/research/PITFALLS.md` §Pitfall 2 (copyright), §3 (chunking — informs requirement-level records), §4 (CSF version confusion), §9 (traceability/versioning).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all versions verified against PyPI + host; all project-mandated; slopcheck [OK].
- CSF 2.0 source + allow-list: HIGH — extracted and counted live (106 clean / 79 withdrawn) against the NIST endpoint.
- Crosswalk sourcing: MEDIUM — OLIR=1.1 and ISAGCA=PDF confirmed; the exact bridge completeness and final edge set require Rick's curation (as CONTEXT specified).
- 62443 skeleton facts: MEDIUM — structures verified from secondary sources; exact ID inventories are a D-07 human-confirm task (paywalled standards).
- Pitfalls: HIGH — the withdrawn-ID trap was directly observed in the live data.

**Research date:** 2026-06-05
**Valid until:** 2026-07-05 (stack stable ~30 days; the NIST JSON endpoint shape and CSF 2.0 ID set are stable; re-verify the endpoint path if NIST reorganizes CSRC).
