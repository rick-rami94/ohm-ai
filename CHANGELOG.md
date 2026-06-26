# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed
- **Re-based the standards layer from IEC 62443 to NIST-only** (ADR-001): NIST CSF 2.0 +
  SP 800-53 Rev 5 (with the SP 800-82 Rev 3 OT overlay), informed by SP 800-30. The
  crosswalk is now CSF 2.0 ↔ 800-53, sourced from the official public-domain NIST OLIR
  mappings. This removes all third-party copyright exposure and makes the project freely
  publishable as open source.
- Generalized the standards model: `baseline` / `control_family` / `ot_overlay` /
  `ot_tailoring` / `source_ref`; `CrosswalkEdge` uses the NIST OLIR relationship vocabulary.
- **Default PDF text engine is now pypdf (BSD)**; PyMuPDF (AGPL-3.0) moved to an optional
  `[pymupdf]` extra, imported lazily so the MIT core never imports AGPL code.

### Added
- Offline, key-free demo (`python -m ohm_ai.demo`) over synthetic "Cascade Falls Water
  Treatment Plant" evidence: catalog build → evidence ingest → CSF↔800-53 projection.
- CI gate (ruff, mypy, bandit, pip-audit, gitleaks, pytest + coverage), MIT LICENSE,
  NOTICE (licensing boundary), Makefile, Dockerfile, Dependabot.

### Notes
- Phase 1 (Standards-as-Data + Crosswalk) and Phase 2 (Evidence Pipeline) are implemented;
  the standards catalog ships 106 CSF 2.0 subcategories + a curated SP 800-53 Rev 5 OT
  subset. The grounded multi-agent assessment (RAG + eval gate) is Phase 4.
