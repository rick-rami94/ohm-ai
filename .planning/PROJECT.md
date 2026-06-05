# Ohm AI

## What This Is

Ohm AI is a local-first, multi-agent OT/ICS cybersecurity assessment tool. It ingests site evidence (network diagrams, asset inventories, interview notes, firewall/ACL configs, vulnerability scan exports, policies & procedures, and prior assessments), evaluates it against IEC 62443 (parts 3-2, 3-3, 2-1) and NIST CSF 2.0, and produces conformance/maturity scores, a full assessment report, and a prioritized remediation roadmap. It is a working tool for an OT cybersecurity consulting practice — the assessor's analytical engine, not a client-facing SaaS.

## Core Value

Turn a pile of raw OT site evidence into a defensible, standards-mapped assessment (scores → report → remediation roadmap) **without any client data leaving the assessor's machine.**

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. -->

- [ ] Intake and normalize heterogeneous site evidence: network diagrams, asset inventories, interview notes, firewall/ACL configs, vuln scan exports, policies & procedures, prior assessments
- [ ] Multi-agent analysis organized by assessment domain (e.g., network architecture / zones & conduits, access control, asset management, incident response, security program/governance)
- [ ] Map findings to IEC 62443-3-2 (zones, conduits, risk assessment, target SLs)
- [ ] Map findings to IEC 62443-3-3 (system security requirements, SL 1–4)
- [ ] Map findings to IEC 62443-2-1 (OT security management program maturity)
- [ ] Map findings to NIST CSF 2.0 (all 6 functions including Govern)
- [ ] Produce conformance/maturity scores against the in-scope frameworks
- [ ] Generate a full narrative assessment report (findings, evidence, risk ratings, exec summary)
- [ ] Generate a prioritized remediation roadmap (ranked findings with effort/impact, phased fixes)
- [ ] Local web UI to upload evidence, run an assessment, and review outputs
- [ ] Run entirely on local models (no client data leaves the machine)

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Cloud/API LLM calls on client data — privacy is the core value; client OT data must stay local
- Multi-tenant / client-facing SaaS — v1 is a single-user assessor tool
- Live/agentic connection to OT networks or active scanning — Ohm AI analyzes provided evidence, it does not touch production OT systems
- Sector-specific regulatory frameworks (NERC CIP, TSA, EPA) — deferred; v1 focuses on 62443 + NIST CSF
- IEC 62443-4-2 (component-level requirements) — deferred to a later milestone

## Context

- **User:** Rick Ramirez — cybersecurity / ISRM professional building a consulting practice. This tool operationalizes a site cybersecurity risk framework into a proprietary consulting asset. Comfortable Python scripter (can read/run/tweak code with guidance), domain expert in OT security.
- **Domain reality:** OT/ICS assessments draw on Purdue-model architecture (L0–L5), zone/conduit partitioning, protocol awareness (Modbus, DNP3, OPC-UA, EtherNet/IP), and consequence-driven risk ranking. Evidence arrives in messy, heterogeneous formats (PDFs, spreadsheets, config text dumps, scanner exports).
- **Why local-first:** Client OT data (network topology, vulnerabilities, asset details) is extremely sensitive — exposure is both a confidentiality and a safety risk. Privacy is non-negotiable, which forces a strictly-local model architecture.
- **Standards depth:** Conformance mapping is citation-heavy. Strong retrieval (RAG over standards text) will likely be needed to compensate for local models being weaker than frontier API models at dense standards reasoning.

## Constraints

- **Security/Privacy**: Strictly local AI models (Ollama / llama.cpp class); no client data sent to external APIs — OT client data must never leave the assessor's machine.
- **Tech stack**: Python-based (matches user's comfort and the local-LLM + multi-agent ecosystem).
- **Architecture**: Multi-agent, organized by assessment domain.
- **Interface**: Local web UI (runs on the assessor's machine).
- **Quality risk**: Local models are weaker at dense, citation-heavy standards reasoning — mitigate with retrieval/RAG and structured prompting.

## Key Decisions

<!-- Decisions that constrain future work. Add throughout project lifecycle. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Strictly local LLMs (no API on client data) | OT client data privacy is the core value; safety/confidentiality risk | — Pending |
| Multi-agent split by assessment domain | Maps cleanly onto both 62443 and NIST CSF; mirrors how assessors actually reason | — Pending |
| Scope frameworks: 62443-3-2, -3-3, -2-1 + NIST CSF 2.0 | Covers risk/zones, system requirements, program maturity, and modern CSF incl. Govern | — Pending |
| Outputs: scores → report → remediation roadmap | Full consulting deliverable chain, not just a checklist | — Pending |
| Local web UI over CLI | More polished review experience for reports; acceptable build cost for a comfortable scripter | — Pending |
| Single-user v1 (no multi-tenant) | It's the assessor's engine, not a client product — keeps scope tight | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-06-05 after initialization*
