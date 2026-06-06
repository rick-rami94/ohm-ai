# Phase 4: Zones & Conduits Vertical Slice (RAG + Grounded Agent + Eval Gate) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-05
**Phase:** 4-Zones & Conduits Vertical Slice (RAG + Grounded Agent + Eval Gate)
**Areas discussed:** Agent stack & model, Defensibility policy, Eval harness & gate, Slice scope & report, Grounding corpus

---

## Agent stack & model

### Orchestration framework
| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic-AI now, LangGraph seam later | Pydantic-AI for typed agent contract; clean boundary so Phase 8 can wrap in LangGraph if needed | ✓ |
| Pydantic-AI, commit fully | Pydantic-AI all the way; durable checkpoints handled at job level in Phase 8 | |
| LangGraph now | Establish explicit state-machine + durable checkpoints in this slice | |

**User's choice:** Pydantic-AI now, LangGraph seam later → **D-01**

### Reference machine + model tier
| Option | Description | Selected |
|--------|-------------|----------|
| Mac M4 Max 128GB / 70B | Apple Silicon 70B-class, the research "defensible deliverable" tier | |
| 24GB GPU / Qwen3 32B | Single 24GB card, Qwen3 32B Q4_K_M | |
| Both: 32B dev, 70B gate | Develop on 32B, gate on 70B | |
| Let me specify hardware | User provides actual reference box | ✓ |

**User's choice:** *Specified freeform* — "Ubuntu server 96GB RAM and 12GB GPU on an old Mac Pro 5,1" → **D-02**
**Notes:** Reflected back the honest implications — 12GB GPU is the *marginal* tier (no 70B), which makes RAG/reranking/abstention/eval-gate/HITL load-bearing (exactly what this phase builds, D-02); and the torch-wheel landmine resolves via a two-machine split — ML stack on Ubuntu (Linux torch wheels), Mac dev box mocks the LLM (D-03).

### Primary model pick (given 12GB VRAM + 96GB RAM)
| Option | Description | Selected |
|--------|-------------|----------|
| Qwen3 30B-A3B (MoE) | MoE ~3B active params; exploits 96GB RAM, fast with offload | ✓ |
| Qwen3 14B dense Q4 | Fits fully in 12GB VRAM, fastest, weakest reasoning | |
| Qwen3 32B dense, offloaded | Strongest dense, slow (heavy CPU offload; Xeons lack AVX2) | |
| Let me specify model | User names a model | |

**User's choice:** Qwen3 30B-A3B (MoE) → **D-04**
**Notes:** Flagged for research — confirm Ollama tag + offload speed on the Mac Pro 5,1 Westmere Xeons (likely no AVX2).

---

## Defensibility policy

### Abstention trigger (RAG-04)
| Option | Description | Selected |
|--------|-------------|----------|
| Retrieval floor + citation precondition | Abstain if retrieval below floor OR no verified citation | ✓ |
| Citation-as-precondition only | Always reason; verdict w/o verified citation → abstain | |
| Retrieval-gated only | Decide up front from retrieval strength | |

**User's choice:** Retrieval floor + citation precondition (both gates) → **D-05**

### Citation verification strictness (RAG-03)
| Option | Description | Selected |
|--------|-------------|----------|
| ID exact + quote overlap, else quarantine | Clause ID exact-exists + normalized-overlap quote; near-miss quarantined | ✓ |
| Exact substring, reject on miss | Strictest; high reject rate from a paraphrasing model | |
| Clause-ID exact only; quote advisory | Loosest; weakest defensibility | |

**User's choice:** ID exact + quote overlap, else quarantine → **D-06**

### Confidence scale (ASMT-06)
| Option | Description | Selected |
|--------|-------------|----------|
| 3-level + justification | high/med/low tied to evidence + retrieval, with justification | ✓ |
| Numeric 0–1 score | Continuous; hard to calibrate on a marginal model | |
| 3-level, no justification | Discrete only, least auditable | |

**User's choice:** 3-level + justification → **D-07**

### Surfacing abstentions / low-confidence
| Option | Description | Selected |
|--------|-------------|----------|
| Evidence-gap checklist | First-class output; needs-human-review / collection list | ✓ |
| Surface, partitioned | Kept but separated from adjudicable findings | |
| Drop below threshold | Discard; risky given liability | |

**User's choice:** Evidence-gap checklist → **D-08**

---

## Eval harness & gate (QUAL-04)

### Gold-set authorship
| Option | Description | Selected |
|--------|-------------|----------|
| Rick authors, from Phase 2 fixtures | Domain-expert ground truth on existing fixtures | ✓ |
| LLM-assisted draft, Rick adjudicates | Faster volume; risk of smuggled errors | |
| Curate from past engagements | Most realistic; depends on shareable material | |

**User's choice:** Rick authors, from Phase 2 fixtures → **D-09** (`autonomous: false`)

### Case mix
| Option | Description | Selected |
|--------|-------------|----------|
| All 4, incl. abstention + traps | Conformant, non-conformant, insufficient, false-conformance traps | ✓ |
| Conformant + non-conformant only | Doesn't exercise abstention/hallucination | |
| Claude proposes the mix | Balanced distribution proposed at planning | |

**User's choice:** All 4, incl. abstention + false-conformance traps → **D-10**

### Gate bar
| Option | Description | Selected |
|--------|-------------|----------|
| Zero hallucinated cites + capped false-conf. | Hallucination = hard fail; false-conf ≤ cap; track over-abstention | ✓ |
| Both rates capped (non-zero ok) | Tolerances on both; allows some fabricated citations | |
| Let me set exact numbers | User specifies thresholds | |

**User's choice:** Zero hallucinated cites + capped false-conformance → **D-11**
**Notes:** Exact false-conformance cap % left to planning (depends on final gold-set size).

### Gate wiring
| Option | Description | Selected |
|--------|-------------|----------|
| Release gate on Ubuntu, blocks Phase 5 | Runs vs real model on Ubuntu; precondition for Phase 5 | ✓ |
| Automated CI gate every run | Needs real model reachable from CI | |
| Manual checkpoint | Run by hand, record in manifest | |

**User's choice:** Release gate on Ubuntu, blocks Phase 5 → **D-12**

---

## Slice scope & report (ASMT-04)

### Agent inputs
| Option | Description | Selected |
|--------|-------------|----------|
| Topology + firewall IR + assets | Confirmed TopologyDraft + FirewallRuleIR + normalized assets | ✓ |
| Topology + firewall IR only | Defer asset-criticality | |
| Claude picks minimal viable | Thinnest input that proves the loop | |

**User's choice:** Topology + firewall IR + assets → **D-13**

### 62443-3-2 (ZCR) scope
| Option | Description | Selected |
|--------|-------------|----------|
| Zones/conduits + target SL + boundary conformance | Core of ZCR; defer quantitative risk | ✓ |
| Full ZCR 1–5 incl. risk assessment | Risks overscoping the slice | |
| Boundary conformance only | Thinnest; no zone/SL reasoning | |

**User's choice:** Zones/conduits + target SL + boundary conformance → **D-14**

### Persistence (Phase 3 not built)
| Option | Description | Selected |
|--------|-------------|----------|
| Define minimal seed schema, coordinate w/ Phase 3 | Thinnest Finding+manifest record, seed for Phase 3 to generalize | ✓ |
| Build Phase 3 first (reorder) | Cleanest contract; pauses Phase 4 | |
| Ad hoc on Phase 2 store pattern | Fastest, highest retrofit risk | |

**User's choice:** Define minimal seed schema, coordinate with Phase 3 → **D-15**
**Notes:** "Build Phase 3 first" was explicitly offered (research warns traceability can't be retrofitted) and declined to keep Phase 4 moving; seed schema designed for Phase 3 to generalize. Recorded under Deferred Ideas.

### Mini-report
| Option | Description | Selected |
|--------|-------------|----------|
| Structured findings → Markdown + per-zone stub | Structured records + deterministic Markdown + conformance stub; adjudication fields present | ✓ |
| Markdown summary only | No stub, no adjudication fields | |
| Let me specify | User describes format | |

**User's choice:** Structured findings → Markdown + per-zone conformance stub → **D-16**

---

## Grounding corpus (RAG-01/RAG-02 + copyright)

| Option | Description | Selected |
|--------|-------------|----------|
| Authored rubric now; BYO-copy seam deferred | Index authored rubric + CSF 2.0 (zero-verbatim); seam for BYO copy, defer indexing verbatim | ✓ |
| Authored rubric + BYO verbatim now | Also index local licensed copy; stronger retrieval, more work + zero-ship enforcement | |
| CSF 2.0 + rubric only, no 62443 verbatim ever | Simplest legally, lowest fidelity | |

**User's choice:** Authored rubric now; BYO-copy seam deferred → **D-17**
**Notes:** Honors Phase 1's zero-verbatim posture and its explicit deferral of BYO licensed-copy ingestion to Phase 4.

---

## Claude's Discretion

- LanceDB wiring + index layout; standards-corpus index kept physically separate from the Phase 2 evidence index
- Reranking always-on (bge-reranker-v2-m3); model/threshold tuning
- Reuse/adapt Phase 2 clause-aware chunking for the standards corpus
- Retrieval `k`, relevance-floor threshold (D-05), citation normalized-overlap threshold (D-06) — defaults tuned vs the gold set
- Closed-context prompt/system-prompt design enforcing grounding + abstention
- Per-engagement vector namespacing following the Phase 2/3 isolation pattern
- pytest structure for the eval harness + mocked-LLM unit-test seams

## Deferred Ideas

- Build Phase 3 (Traceability Data Model) first — offered and declined; seed schema designed for Phase 3 to generalize
- Indexing the assessor's BYO verbatim licensed 62443 copy (seam only this phase)
- Full quantitative 62443-3-2 risk-assessment ZCR steps
- Real deterministic scoring engine + cross-framework projection (Phase 6)
- Human-in-the-loop adjudication UI + narrative report-writer + remediation roadmap (Phase 7)
- LangGraph workflow graph / durable checkpoints / resumability (Phase 8)
- Other assessment domains + remaining frameworks (Phase 5, gated by this phase's eval harness)
