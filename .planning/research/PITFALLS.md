# Pitfalls Research

**Domain:** Local-first, multi-agent OT/ICS cybersecurity assessment tool (standards-conformance reasoning over IEC 62443 + NIST CSF 2.0)
**Researched:** 2026-06-05
**Confidence:** HIGH on copyright/licensing, RAG, multi-agent, determinism (Context7-adjacent + official sources). MEDIUM on local-model quality ceiling specifics (rapidly moving; verify against current models at build time).

> The existential risk for Ohm AI is **a confident, well-formatted, wrong assessment**. A frontier-API tool that occasionally hallucinates is annoying. A *local-model* compliance tool that fabricates a control mapping or a citation, and then prints it inside a "defensible" report with a consultant's name on it, is a liability event — it can mislead a client about real OT safety/security posture and damage the consulting practice's credibility. Every pitfall below is ranked against that single failure: **does it produce an output the assessor would sign but shouldn't?**

---

## Critical Pitfalls

### Pitfall 1: Fabricated control mappings and citations (the existential risk)

**What goes wrong:**
A local 7B–70B model asserts that evidence satisfies a specific requirement (e.g. "meets IEC 62443-3-3 SR 5.1 network segmentation") and cites a clause — but the clause number is wrong, the clause says something different, or the evidence never supported the claim. Local models hallucinate citations *more* than frontier models because they are weaker at the dense, cross-referenced reasoning standards demand, and they are fluent enough to make the fabrication look authoritative. In a compliance deliverable this is the worst-possible output: it is wrong *and* it looks defensible.

**Why it happens:**
- The model is rewarded (by training) for fluent completion, not abstention. Asked "which control does this satisfy?" it will name one rather than say "insufficient evidence."
- Standards reasoning requires holding clause text + sub-requirements + evidence simultaneously; smaller models lose the thread and confabulate the join.
- Without enforced grounding, the model generates the *answer first* and the *citation second* as decoration.

**How to avoid:**
- **Citation-as-precondition, not decoration.** Every claim must carry a citation that is *mechanically verifiable* against the retrieved chunk: the cited clause ID must exist in the corpus, and the quoted text must be a substring (or high-overlap match) of an actually-retrieved chunk. Reject/flag any claim whose citation fails interval/substring verification rather than trusting the model's self-report.
- **Closed-book is forbidden; closed-context is required.** The model may only reason over retrieved standard text + provided evidence. Prompt: "If the retrieved text does not support a determination, output `INSUFFICIENT_EVIDENCE` and stop." Make abstention a first-class, rewarded output.
- **Faithfulness/entailment check as a separate pass.** Decompose each finding into atomic claims, then verify each claim is *entailed* by (a) the cited clause and (b) the cited evidence, using a separate verifier step (LLM-as-judge or NLI model). Span-level verification (which fragment is unsupported) beats answer-level pass/fail.
- **Confidence thresholds + tiered human-in-the-loop.** Score each finding's grounding strength. High-grounding → auto-include but flagged for review; low-grounding → must be human-confirmed before it can enter the report; failed-verification → quarantined, never silently dropped.
- **Eval harness with a gold set.** Before trusting any model, build a small hand-labeled set of (evidence → correct control mapping → correct citation) cases per framework. Measure hallucinated-citation rate and false-conformance rate. Treat these as release gates, not nice-to-haves.

**Warning signs:**
- Citations that are plausibly formatted but point to nonexistent clause IDs (e.g. "SR 7.9" when -3-3 stops at 7.8).
- The same evidence maps to many controls with uniformly high confidence (over-eager matching).
- Findings phrased with certainty ("fully conforms") on thin evidence.
- Eval set shows the model never outputs `INSUFFICIENT_EVIDENCE` even when it should.

**Phase to address:**
Foundational. The grounding/citation-verification contract and the eval harness must exist **before** any report-generation phase — they are the architecture's spine, not a polish step. Build the eval harness in the earliest RAG/agent phase.

---

### Pitfall 2: Embedding paywalled IEC 62443 text into the corpus (legal/IP landmine)

**What goes wrong:**
The natural way to build standards-grounded RAG is to ingest the full standard text, chunk it, embed it, and store it. For NIST CSF this is fine. For **IEC/ISA 62443 it is a copyright violation.** The 62443 series is paywalled, copyrighted by IEC/ISA, and redistribution/reproduction "in any form, electronic or mechanical" requires written permission. ISA has *explicitly* stated that entering ISA IP into AI tools and creating AI-derived works from it is prohibited without express written permission. A consulting tool that ships (or even stores) verbatim 62443 chunks is exposed to the standards body that certifies the very practitioners using it.

**Why it happens:**
- Developers treat all standards identically ("it's a public framework").
- RAG tutorials assume you own/can-redistribute the corpus.
- The privacy framing ("everything is local, nothing leaves the machine") creates a false sense that copyright doesn't apply — but storing/embedding a copyrighted work is still reproduction regardless of locality.

**How to avoid:**
- **Treat NIST CSF 2.0 and IEC 62443 as two legally distinct corpora.**
  - *NIST CSF 2.0:* public domain (NIST works are not subject to US copyright; royalty-free worldwide reuse granted). Embed the full text freely — this is your safe, deep RAG corpus. Use the official CSF Reference Tool exports (machine-readable subcategories) as the source of truth.
  - *IEC 62443:* do **not** ship or redistribute verbatim text. Options, in order of safety:
    1. **Bring-your-own-standard:** the assessor (who lawfully purchased the 62443 bundle) points Ohm AI at their *own licensed copy* on their *own machine* for local RAG. The tool ships *no* 62443 text; it ingests the user's licensed PDF locally. This keeps reproduction private and tied to a lawful license, and matches the local-first ethos. (Still review the license terms — some prohibit AI ingestion outright; document this for the user.)
    2. **Structured requirement skeleton, authored not copied:** ship a database of *requirement identifiers and your own paraphrased rubric* (e.g. "SR 5.1 — network segmentation; assess presence of zone/conduit boundaries"). Identifiers and short factual descriptors are far weaker copyright subjects than verbatim clause prose. Author the rubric yourself from domain expertise; cite *to* the standard the user owns rather than reproducing it.
    3. **Hybrid:** ship the skeleton (option 2) + at runtime retrieve verbatim text from the user's licensed local copy (option 1) for grounding.
- **Make the legal posture explicit in the product:** a setup step where the assessor confirms they hold a valid 62443 license and supplies their own copy. Log this.
- **Get a lawyer's read** before shipping any 62443-derived rubric if the practice scales; this research is not legal advice.

**Warning signs:**
- The repo or installer contains 62443 PDF/text files.
- Embeddings DB built from 62443 ships with the app.
- Rubric text is verbatim clause prose rather than authored paraphrase.

**Phase to address:**
Corpus/RAG ingestion phase — must be decided *before* building the 62443 retrieval path, because it dictates the entire ingestion architecture (ship-corpus vs. bring-your-own). Highest-priority non-AI design decision in the project.

---

### Pitfall 3: Naive chunking of clause-structured standards destroys retrieval

**What goes wrong:**
Fixed-size/character chunking splits a control's requirement from its qualifications, rationale, and sub-requirements. The retriever then surfaces a fragment that *looks* relevant but is missing the dependent clause that changes its meaning — or it retrieves the wrong document/part entirely (Document-Level Retrieval Mismatch). For 62443, which is deeply nested (parts → SRs → REs → SL tables) and cross-referenced, naive chunking guarantees the model reasons over mutilated requirements. Garbage retrieval → confident wrong mapping (feeds Pitfall 1).

**Why it happens:**
- Default RAG splitters (fixed token windows, recursive character splitting) ignore document hierarchy.
- Standards have a structure (clause/sub-clause/requirement enhancement) that is invisible to a character counter.
- "It retrieved *something* relevant" passes a casual eyeball test but fails on the cases that matter.

**How to avoid:**
- **Clause-aware / structure-aware chunking.** Parse the document hierarchy (part → clause → SR → RE) and make the *requirement* the chunk unit, not N tokens. Pattern-match the numbering scheme.
- **Parent-document retrieval.** Retrieve on small precise passages but feed the *full enclosing clause/section* to the generator, so the model sees the requirement with all its qualifications.
- **Rich metadata per chunk:** framework, version, part, clause ID, SL applicability, and a list of cross-referenced clauses. Filter retrieval by framework+version before semantic search.
- **Document-level synthetic summary** injected into each chunk's context to prevent retrieving from the wrong part.
- **Retrieval eval, not just generation eval:** for each gold case, assert the correct clause is in the top-k retrieved set. If retrieval misses, generation cannot recover.

**Warning signs:**
- Chunks that begin mid-sentence or end before "...unless" / "...except where SL ≥ 3".
- Top-k retrieval frequently returns adjacent-but-wrong controls.
- High generation quality on simple controls, collapse on controls with enhancements/SL conditionals.

**Phase to address:**
RAG ingestion + retrieval phase. Build retrieval eval in the same phase as the eval harness (Pitfall 1).

---

### Pitfall 4: Version confusion — CSF 1.1 vs 2.0, and 62443 editions

**What goes wrong:**
The corpus, the model's training data, and the assessor's mental model can disagree on framework version. CSF 1.1 (5 functions, 108 subcategories) vs CSF 2.0 (6 functions incl. **Govern**, 106 subcategories) reorganized and renumbered content — Governance/Business Environment/Supply Chain moved from Identify into the new Govern function. A model trained largely on 1.1-era text will silently produce 1.1 mappings (or invent IDs that existed in 1.1 but moved in 2.0). 62443 parts also have editions (e.g. -2-1 Ed. 2.0 2024). Result: the report claims to assess "CSF 2.0" but maps to a phantom 1.1 structure.

**Why it happens:**
- Training data skews to the older, more-published version.
- No version is pinned in retrieval, so 1.1 and 2.0 chunks (if both present) compete.
- Subcategory IDs look stable but their function/category membership changed.

**How to avoid:**
- **Pin version as a hard retrieval filter and a system-prompt invariant** ("You assess against NIST CSF 2.0 only. The GOVERN function exists. Identify no longer contains Governance.").
- **Single-version corpus** per framework version; do not mix 1.1 and 2.0 text in one index.
- **Validate every emitted subcategory ID against a known-good 2.0 control list** (from the official CSF Reference Tool). Reject IDs not in the 2.0 set.
- Use NIST's official 1.1→2.0 informative-reference crosswalk if any legacy mapping is ever needed.
- For 62443, record the exact part **and edition** in metadata and in the report.

**Warning signs:**
- Output references "Identify > Governance (ID.GV)" — that's 1.1; in 2.0 it's GOVERN (GV).
- Subcategory IDs that don't appear in the official CSF 2.0 list.
- Reports that don't state the framework *version/edition* assessed.

**Phase to address:**
Corpus ingestion (version pinning) + output validation (ID allow-list). Cheap to prevent, embarrassing to ship.

---

### Pitfall 5: Multi-agent systems with weak local models drift, loop, and talk past each other

**What goes wrong:**
Domain-split agents (network/zones, access control, asset mgmt, IR, governance) coordinating via local models hit the documented multi-agent failure cluster: inter-agent misalignment (agents duplicate work, forget their role, or contradict each other), context loss (one agent's output overflows the next agent's context window and detail silently vanishes), and termination failures (agents loop, re-deliberate, never converge — "free" because local, but slow and sometimes endless). Studies put multi-agent failure rates at 40–86% in production, with inter-agent misalignment the single largest category. Weaker local models amplify all of this.

**Why it happens:**
- Underspecified roles/handoff contracts; agents improvise.
- Local models have smaller effective context and weaker instruction-following, so handoffs lose fidelity.
- No explicit termination/convergence criteria; "discuss until done" never ends with a model that won't decisively conclude.
- Free local inference removes the cost signal that normally caps runaway loops.

**How to avoid:**
- **Prefer a deterministic orchestrator over emergent agent chat.** Use a fixed pipeline (router → per-domain analyzer → verifier → aggregator) with code-controlled handoffs, not open-ended agent-to-agent negotiation. The "multi-agent" structure is for *modularity and prompt scoping*, not for autonomous coordination.
- **Strict, schema-typed handoffs.** Each agent's output is a validated structured object (see Pitfall 6), not free text, so the next stage gets clean input and context loss is bounded.
- **Hard caps:** max iterations per agent, max total wall-clock, mandatory termination on cap with an explicit "incomplete" status rather than a fabricated completion.
- **Single-responsibility agents** with narrow, non-overlapping domains mapped to assessment areas — reduces duplication/misalignment.
- **Context budgeting:** never pass a full prior transcript; pass only the typed result. Summarize/curate what crosses a boundary.

**Warning signs:**
- Two domain agents report on the same evidence with conflicting conclusions.
- Assessment runs that take far longer than expected with agents re-examining the same evidence.
- Later agents' outputs reference details that don't match what earlier agents actually produced (context loss).
- Runs that never terminate without a manual kill.

**Phase to address:**
Orchestration/agent architecture phase. Lock the pipeline-vs-emergent decision and the handoff schema before scaling beyond one agent.

---

### Pitfall 6: Inconsistent structured output from local models breaks the pipeline silently

**What goes wrong:**
Findings, scores, and mappings must be machine-consumable (to flow into report + roadmap + traceability DB). Unconstrained local models return malformed JSON, extra commentary, or hallucinated fields a meaningful fraction of the time (commonly cited ~6–15% failure without enforcement). At assessment scale these are silent dropouts: a finding that fails to parse vanishes, or a hallucinated field pollutes a score.

**Why it happens:**
- Local models are weaker at strict format adherence than frontier models.
- "Please return JSON" in a prompt is a request, not a guarantee.
- Failures are silent — bad JSON is caught by a try/except that drops the record.

**How to avoid:**
- **Constrained/grammar-based decoding**, not prompt-pleading. Use schema-enforced generation (e.g. Outlines, llama.cpp GBNF grammars, Ollama structured outputs, or a Pydantic-validated pipeline). With schema enforcement, parse-failure drops below ~0.1%.
- **Validate every object against a Pydantic schema**; on failure, retry-with-repair, then route to a quarantine queue — **never silently drop**.
- **Distinguish schema-valid from content-valid:** the schema being valid says nothing about whether the *content* is hallucinated. Content correctness is Pitfall 1's job; schema enforcement only guarantees the container.
- Keep schemas small and flat; large nested schemas degrade local-model adherence.

**Warning signs:**
- Finding counts that don't reconcile between stages (inputs > outputs).
- Try/except blocks around JSON parsing that log-and-continue.
- Occasional `null`/empty fields the schema technically allowed.

**Phase to address:**
Agent/IO contract phase — same phase as the handoff schema (Pitfall 5).

---

### Pitfall 7: Trusting vision/OCR extraction of network diagrams as ground truth

**What goes wrong:**
OT network diagrams (Purdue-model topology, zones/conduits) arrive as images/PDF/Visio exports. VLMs read node labels and text *okay* but fail badly on **connection topology** — edge-level F1 below 0.30 across both open and closed models. For a tool whose core 62443-3-2 analysis is *zones and conduits* (i.e. which assets connect across which boundaries), getting the edges wrong is getting the entire architectural assessment wrong — and a local VLM is weaker still than the GPT-4V/Claude tier those benchmarks tested.

**Why it happens:**
- VLMs are trained on natural images, not dense engineering diagrams with crossing lines, arrows, and implicit grouping.
- Topology is relational; OCR-style extraction captures labels, not the graph.
- A diagram-to-text result *looks* complete (all the device names are there), masking that the connections are wrong.

**How to avoid:**
- **Prefer source files over rendered images.** If a Visio/drawio/structured export exists, parse the XML/shape-and-connector data directly — far more reliable than VLM edge inference.
- **Human-in-the-loop confirmation of topology.** Treat VLM diagram output as a *draft graph the assessor corrects*, not an authority. Present the extracted zones/conduits/connections for explicit sign-off before any 62443-3-2 reasoning runs on them.
- **Triangulate edges** against other evidence (firewall rules, ACLs, asset inventory subnets) — connectivity asserted by a diagram but contradicted by firewall config is a flag, not a fact.
- **Never let a low-confidence diagram extraction silently drive a conformance score.** Gate it behind confidence + human review.

**Warning signs:**
- Extracted topology with missing or invented links vs. the actual diagram.
- Zone/conduit findings that contradict the firewall/ACL evidence.
- Assessor surprised by the connectivity the tool "found."

**Phase to address:**
Evidence intake/parsing phase. Build the human-confirm-topology step before zone/conduit analysis.

---

### Pitfall 8: Assuming one evidence format — inventories and firewall configs are heterogeneous dialects

**What goes wrong:**
Asset inventories arrive as wildly varying spreadsheets (no common schema, inconsistent columns, free-text asset types). Firewall/ACL configs come in vendor-specific dialects — Cisco ASA (message-ID/positional), FortiGate (key-value), Palo Alto (CSV positional / set-syntax), Check Point, etc. — with different semantics for objects, zones, rule order, and implicit defaults. A parser tuned to one dialect silently mis-parses another (e.g. misreads rule order, ignores an implicit deny, mismaps a zone), and the access-control/segmentation findings are wrong while looking fine.

**Why it happens:**
- Each vendor has distinct syntax *and semantics*; "a firewall rule" is not a portable concept.
- Rule order and implicit defaults carry security meaning that naive parsing drops.
- Spreadsheets have no enforced schema; column meaning is human-inferred.

**How to avoid:**
- **Vendor-agnostic intermediate representation (IR).** Normalize every config into a canonical model (extended 5-tuple + zones + action + order + source-vendor metadata) before analysis. Detect vendor first, parse with the right dialect adapter, emit IR. This is a known, proven pattern (firewall migration tools and research IRs do exactly this).
- **Preserve rule order and implicit defaults** in the IR — these are load-bearing for segmentation findings.
- **Schema-map asset inventories with confirmation:** auto-detect columns, then have the assessor confirm the mapping (asset name / type / zone / IP / criticality) rather than guessing silently.
- **Fail loud on unknown dialects/columns** — surface "couldn't confidently parse this Fortinet block" instead of partial-parsing it.
- Start with the dialects the practice actually encounters; don't build all vendors up front.

**Warning signs:**
- Access-control findings that ignore an obvious implicit-deny or shadowed rule.
- Asset counts that don't match the source spreadsheet.
- A config that parsed "successfully" but produced zero rules.

**Phase to address:**
Evidence intake/parsing phase. Build the IR + per-vendor adapters incrementally; ship with the 2–3 most common dialects.

---

### Pitfall 9: Non-reproducible, non-traceable assessments (defensibility failure)

**What goes wrong:**
The deliverable is supposed to be *defensible*. Two failures destroy that: (1) **non-reproducibility** — re-running the same evidence yields different scores because LLM inference is nondeterministic even at temperature 0 (batch/floating-point variation, not just sampling), so a client asking "re-run it" gets a different answer; (2) **no evidence traceability** — a score or finding exists with no recorded chain back to the specific evidence span + clause that produced it, so it can't be defended, audited, or corrected.

**Why it happens:**
- Temperature-0 is wrongly assumed to mean deterministic; real nondeterminism comes from batching/FP non-associativity and kernel scheduling.
- Findings are stored as prose, not as structured records linking claim → evidence span → clause → model/version.
- No run manifest: which model, which corpus version, which prompts produced this report.

**How to avoid:**
- **Determinism hardening where it matters:** temperature 0 + fixed seed + single-request (disable batching/multiprocessing nondeterminism) for the scoring path; pin model file, quantization, and inference-engine version. Accept that *bit-exact* reproducibility on local hardware is hard — so also:
- **Persist the full provenance, not just the answer.** Every finding/score record stores: the evidence artifact + exact span, the cited clause ID + version, the model + quantization + prompt template + corpus version, and a timestamp. Reproducibility-by-record (you can show *why*) is more defensible than bit-exact re-run anyway.
- **Run manifest** per assessment: pinned model, corpus versions, config hash. Reports cite it.
- **Scores must decompose to evidence.** No aggregate maturity/SL score without a drill-down to the underlying per-control findings and their citations. A score with no traceable basis is not allowed into the report.
- **Snapshot the inputs** so a re-run uses identical evidence, not a re-edited file.

**Warning signs:**
- Re-running an assessment changes scores with no input change and nobody can explain why.
- A finding in the report with no clickable/inspectable evidence + citation behind it.
- No record of which model/corpus version produced a past assessment.

**Phase to address:**
Cross-cutting, but the **traceability data model must be designed in the core data/architecture phase** (it's nearly impossible to retrofit). Determinism hardening goes in the inference/scoring phase.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Embed full IEC 62443 text into shipped corpus | Trivial RAG setup, deep grounding | Copyright violation vs ISA/IEC; reputational/legal exposure to the body that certifies the user | **Never.** Use bring-your-own-licensed-copy or authored rubric. |
| Prompt-only "please return JSON" instead of constrained decoding | Fast to build | ~6–15% silent parse failures → dropped findings | Throwaway prototypes only, never the scoring path |
| Free-text findings, add traceability later | Faster first report | Traceability is near-impossible to retrofit; un-defensible interim deliverables | Never for client-facing output; OK only for a non-shipping spike |
| VLM diagram extraction without human confirm | Looks automated/magical in demo | Wrong zones/conduits silently corrupt 62443-3-2 scores | Demo only; production must gate on review |
| Single firewall dialect parser | Ships sooner | Silent mis-parse of other vendors → wrong access-control findings | OK if tool refuses unknown dialects loudly (fail-closed) |
| Emergent agent-to-agent chat for coordination | Trendy, flexible | Drift, loops, context loss with weak local models | Never as the control flow; use a deterministic orchestrator |
| Skip the eval/gold set, "eyeball" outputs | Saves setup time | No way to detect the existential hallucination risk before it ships | Never — this is the core safety control |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| IEC/ISA 62443 standard | Ingesting/embedding/redistributing copyrighted text into AI tooling (explicitly prohibited by ISA) | Bring-your-own licensed local copy + authored paraphrased rubric; ship no verbatim text |
| NIST CSF 2.0 | Using stale 1.1 structure or training-data IDs | Use official CSF Reference Tool machine-readable 2.0 export as source of truth; validate IDs against it |
| Ollama / llama.cpp | Relying on prompt for JSON; default sampling for "deterministic" scoring | GBNF/structured-output schemas; temp 0 + seed + single-request + pinned model/quant/engine version |
| Local embedding model | Mixing CSF 1.1 and 2.0 (or multiple 62443 editions) in one index | One index per framework version/edition; version as hard retrieval filter |
| Vision/OCR for diagrams | Treating VLM topology output as ground truth (edge F1 < 0.30) | Parse source files when available; human-confirm topology before analysis |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Unbounded multi-agent loops | Assessment runs for hours, agents re-deliberate | Hard iteration + wall-clock caps; deterministic pipeline | Any non-trivial assessment with emergent coordination |
| Re-embedding the whole corpus per run | Slow startup, redundant compute | Persist vector store; re-embed only on corpus version change | As corpus/evidence grows past trivial size |
| Full-transcript context passing between agents | Context overflow, lost detail, slow inference | Pass typed/summarized results only; context budgeting | When a single domain's evidence exceeds the local model's effective context |
| Large monolithic structured-output schema | Local model adherence collapses, more retries | Small flat schemas, decompose extraction | On evidence-heavy domains with many fields |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Any cloud/API call on client OT data (telemetry, "just the embeddings," crash reports) | Violates the core privacy value; exposes sensitive OT topology/vuln data | Audit every dependency for network calls; default-deny egress; document local-only guarantee; no analytics on client data |
| Storing client evidence + assessments unencrypted on the assessor's machine | Single-machine compromise leaks multiple clients' OT secrets | Encrypt the evidence/assessment store at rest; per-client isolation; clear retention/wipe policy |
| Leaking client A's evidence into client B's assessment via shared vector store / cache | Cross-client confidentiality breach | Per-assessment (or per-client) isolated indexes; never co-mingle client evidence in one store |
| Logging full prompts (with embedded client evidence) verbosely | Sensitive OT data in plaintext logs | Scrub/avoid logging evidence content; log IDs + provenance, not raw sensitive text |
| Auto-updating a model/dependency that phones home | Silent egress of data, or changed model invalidating past assessments | Pin everything; manual, reviewed updates; offline-capable install |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Presenting scores/findings as authoritative with no visible uncertainty | Assessor signs a hallucinated finding | Show grounding/confidence per finding; visually distinguish auto-accepted vs needs-review vs quarantined |
| No drill-down from score to evidence + citation | Assessor can't defend the number to the client | Every score/finding links to its evidence span + clause |
| Silent omission of unparseable evidence/findings | Assessor believes coverage is complete when it isn't | Explicit "not assessed / couldn't parse" surfacing; coverage report |
| Burying `INSUFFICIENT_EVIDENCE` as if it were a failure | Assessor over-trusts; abstention hidden | Make abstention a visible, normal, valued outcome the assessor can act on (request more evidence) |
| One-shot "generate report" with no review loop | Assessor rubber-stamps model output | Review/edit/approve workflow before any export; assessor is the author of record |

## "Looks Done But Isn't" Checklist

- [ ] **Citation rendering:** Citations *display* — verify each is mechanically checked against actually-retrieved corpus text (exists + substring match), not just generated.
- [ ] **CSF 2.0 mapping:** IDs render — verify every emitted subcategory ID is in the official 2.0 control list and uses GOVERN, not 1.1's ID.GV.
- [ ] **62443 corpus:** Retrieval works — verify the shipped artifact contains **no** verbatim copyrighted 62443 text and the bring-your-own-copy path is the actual source.
- [ ] **Structured output:** JSON parses in the demo — verify constrained decoding + Pydantic validation + quarantine (not silent drop) under malformed output.
- [ ] **Diagram parsing:** Devices extracted — verify *connections/edges* are correct and gated behind human confirmation before zone/conduit scoring.
- [ ] **Firewall parsing:** One vendor parses — verify other dialects either parse correctly or fail loudly (no silent partial parse); rule order + implicit deny preserved.
- [ ] **Scores:** Numbers appear — verify each decomposes to underlying per-control findings with traceable evidence.
- [ ] **Reproducibility:** Report generates — verify a run manifest (model/quant/engine/corpus version/prompt) is persisted and a re-run is explainable.
- [ ] **Abstention:** Model answers everything — verify it actually emits `INSUFFICIENT_EVIDENCE` on the eval cases that warrant it.
- [ ] **Eval harness:** Outputs look good — verify a gold set exists and hallucinated-citation + false-conformance rates are measured as release gates.

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Shipped verbatim 62443 text | HIGH | Immediately remove from repo/installer/embeddings DB; rebuild corpus on bring-your-own model; assess exposure; legal review. Prevent via Pitfall 2 up front. |
| No traceability data model (retrofit) | HIGH | Re-architect finding store to link claim→evidence→clause→manifest; likely re-run past assessments. Why it must be designed early. |
| Citations unverified, hallucinations in past reports | HIGH | Add mechanical citation verification; re-verify prior assessments; notify affected clients if material errors found. |
| CSF 1.1/2.0 confusion in outputs | MEDIUM | Add ID allow-list validation + version pin; regenerate affected mappings via crosswalk. |
| Malformed-JSON silent drops | MEDIUM | Add constrained decoding + quarantine; replay dropped records from logs if retained. |
| Wrong topology from VLM | MEDIUM | Add human-confirm gate; re-run zone/conduit analysis on corrected graph. |
| Runaway agent loops | LOW | Add iteration/wall-clock caps + termination status; convert to deterministic orchestrator. |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| 1. Fabricated mappings/citations | Foundational RAG + eval-harness phase | Gold-set hallucinated-citation rate & false-conformance rate below release threshold; abstention fires on negative cases |
| 2. Paywalled 62443 in corpus | Corpus/ingestion design phase (earliest) | Repo/installer/embeddings contain zero verbatim 62443; bring-your-own path is the source |
| 3. Naive clause chunking | RAG ingestion/retrieval phase | Retrieval eval: correct clause in top-k for gold cases |
| 4. CSF/edition version confusion | Ingestion (version pin) + output validation | Every emitted ID validates against official 2.0 list; reports state version/edition |
| 5. Multi-agent drift/loops | Orchestration/agent-architecture phase | Caps enforced; typed handoffs; no cross-agent contradictions on shared evidence |
| 6. Inconsistent structured output | Agent IO-contract phase | Constrained decoding + Pydantic; parse-failure rate ~0; quarantine not drop |
| 7. Trusting diagram VLM output | Evidence-intake/parsing phase | Topology human-confirmed before scoring; edges triangulated vs firewall/ACL |
| 8. Heterogeneous evidence dialects | Evidence-intake/parsing phase | IR normalizes ≥2–3 vendor dialects; rule order/implicit-deny preserved; loud fail on unknown |
| 9. Non-reproducible/untraceable | Core data-model phase + inference phase | Provenance recorded per finding; run manifest persisted; scores drill to evidence |

## Sources

- LLM hallucination detection/mitigation & citation grounding: [Deepchecks — hallucination detection & mitigation](https://deepchecks.com/llm-hallucination-detection-and-mitigation-best-techniques/); [arXiv — Citation Grounding via legal citation graphs](https://arxiv.org/html/2606.00898); [arXiv — Attribution techniques for mitigating hallucination in RAG (survey)](https://arxiv.org/html/2601.19927v1); [MDPI — citation-enforced prompting in medical RAG](https://www.mdpi.com/2076-3417/16/6/3013); [Keymakr — preventing LLM hallucinations 2026](https://keymakr.com/blog/preventing-llm-hallucinations-techniques-best-practices-2026/)
- RAG chunking for clause-structured legal/standards text: [arXiv 2510.06999 — Reliable Retrieval in RAG for Large Legal Datasets](https://arxiv.org/abs/2510.06999); [SurePrompts — chunking strategies (parent-document)](https://sureprompts.com/blog/chunking-strategies-for-rag); [Ranjan Kumar — why RAG chunks lie to your retriever](https://ranjankumar.in/rag-engineering-chunking-strategy-production)
- Multi-agent failure modes: [arXiv 2503.13657 — Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/pdf/2503.13657); [Galileo — why multi-agent LLM systems fail](https://galileo.ai/blog/multi-agent-llm-systems-fail); [Augment Code — why multi-agent systems fail & how to fix (2026)](https://www.augmentcode.com/guides/why-multi-agent-llm-systems-fail-and-how-to-fix-them)
- Structured output / local models: [Markaicode — reliable structured output from local LLMs (Ollama)](https://markaicode.com/ollama-structured-output-pipeline/); [TechSy — reliable JSON with Pydantic](https://techsy.io/en/blog/llm-structured-outputs-guide); [arXiv 2408.11061 — StructuredRAG JSON formatting](https://arxiv.org/pdf/2408.11061); [Emre Karatas — grammar-based constrained decoding (Outlines)](https://medium.com/@emrekaratas-ai/structured-output-generation-in-llms-json-schema-and-grammar-based-decoding-6a5c58b698a6)
- IEC 62443 copyright/licensing: [ISA — ISA/IEC 62443 series](https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards); [LF Energy — challenges using IEC standards in open source](https://lfenergy.org/challenges-in-using-iec-standards-in-open-source-nico-rikken-alliander/); [IEC 62443-2-1 Ed 2.0 2024 sample (copyright notice)](https://cdn.standards.iteh.ai/samples/102021/ead9074305be4142a9125ad52d59f546/IEC-62443-2-1-2024.pdf)
- NIST CSF public domain + 1.1 vs 2.0: [NIST — copyright/fair-use/licensing](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications); [NIST — CSF Reference Tool](https://www.nist.gov/cyberframework/nist-cybersecurity-framework-csf-reference-tool); [Security Compass — CSF 1.1 vs 2.0](https://www.securitycompass.com/blog/nist-csf-1-1-vs-2-differences/); [UpGuard — key changes in CSF 2.0](https://www.upguard.com/blog/key-changes-nist-csf-version-2)
- Diagram/VLM extraction limits: [arXiv 2502.04389 — VLM challenges in diagram understanding (edge F1 < 0.30)](https://arxiv.org/html/2502.04389v1); [Medium — comparative study of vision LLMs on architecture diagrams](https://medium.com/@cout.shubham/understanding-architecture-diagrams-using-vision-llms-a-comparative-study-of-four-leading-visual-5de6f8906cc3)
- Firewall config dialects / vendor-agnostic IR: [arXiv 2512.10789 — Natural Language Interface for Firewall Configuration (vendor-agnostic IR)](https://arxiv.org/pdf/2512.10789); [Cisco — Secure Firewall Migration Tool (multi-vendor)](https://www.cisco.com/c/en/us/td/docs/security/firepower/migration-tool/migration-guide-pan/pan2threat-defense-with-the-migration-tool/m-getting-started-with-the-secure-firewall-migration-tool.html)
- Determinism/reproducibility: [Thinking Machines Lab — Defeating Nondeterminism in LLM Inference](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/); [arXiv 2408.04667 — Non-Determinism of "Deterministic" LLM Settings](https://arxiv.org/html/2408.04667v5); [Zansara — temperature 0 does not make an LLM deterministic](https://www.zansara.dev/posts/2026-03-24-temp-0-llm/)

---
*Pitfalls research for: local-first multi-agent OT/ICS standards-conformance assessment tool*
*Researched: 2026-06-05*
