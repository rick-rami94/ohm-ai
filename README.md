# Ohm AI

**A local-first, multi-agent OT/ICS cybersecurity assessment engine.** It turns a pile of raw
operational-technology site evidence into a defensible, NIST-mapped assessment — scores, a
narrative report, and a prioritized remediation roadmap — **without any client data ever leaving
the assessor's machine.**

[![CI](https://github.com/rick-rami94/ohm-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/rick-rami94/ohm-ai/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/rick-rami94/ohm-ai/branch/main/graph/badge.svg)](https://codecov.io/gh/rick-rami94/ohm-ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)

---

## Why

OT/ICS site data — network topology, asset inventories, firewall rules, vulnerability exports — is
among the most sensitive data an organization holds. Its exposure is not just a confidentiality
problem; in operational environments it is a **safety** problem. That single constraint drives the
whole design:

- **Strictly local.** All inference runs on local models (Ollama-class). No cloud APIs touch client
  data. Default-deny egress; the deterministic core makes zero network calls.
- **Defensible, not just generated.** Findings are grounded in retrieved standards text, citations
  are mechanically verified, and the agent abstains ("insufficient evidence") rather than fabricating
  a conformance judgment. A gold-set eval harness gates releases.
- **Deterministic where it must be.** Evidence parsing, scoring arithmetic, and standards crosswalk
  resolution are deterministic code — never an LLM — so they are reproducible and auditable.

## Standards basis — NIST (public-domain)

Ohm AI assesses against **NIST** standards only, which keeps the engine fully open and the mapping
officially traceable:

| Role | Standard |
|------|----------|
| Outcome framework | **NIST CSF 2.0** (all six functions, incl. Govern) |
| Control catalog | **NIST SP 800-53 Rev 5** |
| OT tailoring | **NIST SP 800-82 Rev 3** (modeled as an OT overlay on 800-53 controls) |
| Risk methodology | **NIST SP 800-30** |

The cross-framework **crosswalk is CSF 2.0 ↔ SP 800-53**, derived from the official, public-domain
**NIST OLIR** mappings — so every projection carries a real, citable provenance and an OLIR
relationship type (`equal` / `subset_of` / `superset_of` / `intersects_with` / `not_related`). See
[`ADR-001`](.planning/decisions/ADR-001-nist-rebase.md) for why the project re-based from IEC 62443
to NIST.

## Architecture

```
                 ┌──────────────────── deterministic core (this repo) ────────────────────┐
   raw evidence  │  ingest → parse → normalize        standards-as-data + crosswalk        │
  (PDF/CSV/cfg/  │  ┌───────────────────────┐         ┌──────────────────────────────┐    │
   .nessus/img)  │  │ evidence pipeline      │         │ NIST catalog (CSF + 800-53)  │    │
  ─────────────► │  │ engagement isolation   │         │ CSF↔800-53 OLIR crosswalk    │    │
                 │  │ vendor-aware parsers   │         │ allow-list gate, versioned   │    │
                 │  └───────────┬───────────┘         └───────────────┬──────────────┘    │
                 │              │  normalized EvidenceItems            │ control records    │
                 └──────────────┼──────────────────────────────────────┼───────────────────┘
                                │                                       │
                 ┌──────────────▼───────────────────────────────────────▼───────────────────┐
                 │  AI assessment layer (Phase 4+, runs on a local Ollama box)               │
                 │  RAG over standards → grounded findings → verified citations → abstain    │
                 │  → deterministic scoring → report → remediation roadmap   (eval-gated)    │
                 └───────────────────────────────────────────────────────────────────────────┘
```

The deterministic core is fully offline and key-free (this is what runs in CI). The LLM sits behind
an injectable client, so the assessment layer is exercised with scripted mocks in CI and runs live
only on the assessor's local model host.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Python 3.14.

```bash
uv sync                     # install the deterministic core (MIT/BSD deps only)
uv run python -m ohm_ai.demo   # offline, key-free end-to-end demo
make check                  # run the full quality gate locally
```

### The demo

`python -m ohm_ai.demo` builds the NIST catalog, ingests synthetic evidence for a fictional water
utility through the real evidence pipeline, and projects CSF outcomes onto SP 800-53 — **no LLM, no
network, no API key:**

```
1. NIST standards catalog (deterministic build, no network)
   CSF 2.0 subcategories : 106
   SP 800-53 controls    : 19  (18 with the 800-82 OT overlay)

2. Evidence intake — Cascade Falls Water Treatment Plant (synthetic, fictional)
   Asset inventory  : 10 assets normalized   (Purdue L1 field + L2 control + DMZ)
   Firewall ACL     : 9 rules parsed (vendor=cisco-ios; 4 permit / 5 deny; 1 implicit-deny)

3. CSF 2.0 -> NIST SP 800-53 crosswalk (deterministic, not an LLM)
   PR.IR-01   ->  AC-4 (intersects_with), SC-7 (subset_of)
   PR.AA-01   ->  AC-2 (subset_of), IA-2 (intersects_with)
```

## Security & privacy (the ISRM angle)

Security is a first-class design property, not an afterthought:

- **Data never leaves the machine.** No cloud/API LLM calls on client data; deterministic core makes
  no network calls. Per-engagement isolation namespaces every client's evidence (one client's data
  can never leak into another's assessment).
- **Untrusted-input hardening.** All client-supplied XML is parsed with `defusedxml` (XXE /
  billion-laughs safe); spreadsheets are read as opaque strings (no formula/converter execution);
  unknown firewall/scanner dialects **fail loud** rather than silently partial-parsing.
- **Provenance everywhere.** Every normalized record carries a `SourceSpan` (file + page/row/line) so
  findings and scores trace back to evidence — the foundation for a defensible deliverable.
- **No copyrighted-standards exposure.** Only NIST public-domain content ships; rubric text is
  authored paraphrase with a public NIST citation (see [`NOTICE`](NOTICE)).
- **Supply chain.** CI gate runs ruff, mypy, bandit, pip-audit, and gitleaks on every push; the
  MIT core pulls only permissively-licensed dependencies (PyMuPDF/AGPL is an opt-in extra).

## Project status

Built incrementally; this is an active portfolio project.

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Standards-as-data + CSF↔800-53 crosswalk (NIST) | ✅ implemented (106 CSF + curated 800-53) |
| 2 | Evidence pipeline (ingest/parse/normalize, engagement isolation) | ✅ implemented |
| 3 | Traceability data model + persistence | planned |
| 4 | Network-segmentation vertical slice (RAG + grounded agent + eval gate) | planned |
| 5–9 | Remaining domain agents, scoring, report/roadmap, async jobs, local web UI | planned |

## License

[MIT](LICENSE) © 2026 Rick Ramirez. See [`NOTICE`](NOTICE) for the optional-dependency licensing
boundary and the public-domain standards provenance.
