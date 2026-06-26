<!-- GSD:project-start source:PROJECT.md -->
## Project

**Ohm AI**

Ohm AI is a local-first, multi-agent OT/ICS cybersecurity assessment tool. It ingests site evidence (network diagrams, asset inventories, interview notes, firewall/ACL configs, vulnerability scan exports, policies & procedures, and prior assessments), evaluates it against NIST standards (CSF 2.0 + SP 800-53 Rev 5 controls with the SP 800-82 Rev 3 OT overlay, informed by SP 800-30 risk methodology), and produces conformance/maturity scores, a full assessment report, and a prioritized remediation roadmap. The standards basis is NIST public-domain only (see `.planning/decisions/ADR-001-nist-rebase.md`), so the tool is freely publishable as open source while remaining a working engine for an OT cybersecurity consulting practice. (Re-based from IEC 62443 — do not re-introduce 62443 control content into the catalog.)

**Core Value:** Turn a pile of raw OT site evidence into a defensible, standards-mapped assessment (scores → report → remediation roadmap) **without any client data leaving the assessor's machine.**

### Constraints

- **Security/Privacy**: Strictly local AI models (Ollama / llama.cpp class); no client data sent to external APIs — OT client data must never leave the assessor's machine.
- **Tech stack**: Python-based (matches user's comfort and the local-LLM + multi-agent ecosystem).
- **Architecture**: Multi-agent, organized by assessment domain.
- **Interface**: Local web UI (runs on the assessor's machine).
- **Quality risk**: Local models are weaker at dense, citation-heavy standards reasoning — mitigate with retrieval/RAG and structured prompting.
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

## TL;DR — The Prescriptive Stack
| Layer | Pick | One-line rationale |
|-------|------|--------------------|
| LLM runtime | **Ollama** (dev/default), with a **vLLM** upgrade path if a real GPU box exists | Best agent-framework integration, OpenAI-compatible, grammar-constrained JSON; vLLM only if you need concurrency |
| Primary model | **Qwen3 32B** (24GB GPU) or **Qwen2.5/Qwen3 72B-class** (48GB+ / 64GB+ Mac) | Strongest open instruction-following + long-context grounding at runnable sizes |
| Agent orchestration | **Pydantic-AI 1.x** | Type-safe structured output is the whole game here; native OpenAI-compatible/Ollama support; lowest cognitive load for a Python scripter |
| Embeddings | **bge-m3** (default) or **Qwen3-Embedding-0.6B/4B** | Strong retrieval, long context, runs locally cheaply |
| Reranker | **bge-reranker-v2-m3** | Cheap, big precision lift; critical for citation-heavy standards mapping |
| Vector store | **LanceDB** | Embedded, single-file, zero-ops, hybrid search — fits a single-user local tool exactly |
| PDF/doc parsing | **pypdf** (default fast path, BSD) + **Docling** (structured/scanned) + **PyMuPDF** (optional `[pymupdf]`, AGPL) | pypdf ships in the MIT core; Docling for tables/scans; PyMuPDF is an opt-in high-fidelity engine kept out of the core for licensing |
| OCR (diagrams/scans) | **RapidOCR** (via Docling) / Tesseract fallback | Local, no cloud; diagram text extraction |
| Config/scan parsing | **ciscoconfparse2**, **pandas/openpyxl**, **python-nessus / XML parse** | Purpose-built for ACLs, spreadsheets, Nessus/.nessus exports |
| Web UI | **FastAPI + HTMX** (recommended) or **Reflex** (if you want pure-Python) | Maintainable, durable, no React build; Reflex if you dislike templates |
| Data layer | **Pydantic v2 + SQLite (SQLModel)** | Typed scores/findings; single-file DB matches local-first |
## Recommended Stack
### Core Technologies
| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **Ollama** | 0.6.x+ | Local LLM runtime / OpenAI-compatible server | Derived from llama.cpp but with the best ecosystem fit: nearly every agent framework targets it by default, it exposes an OpenAI-compatible `/v1` endpoint, and since v0.5.0 it enforces `response_format` via json_schema using llama.cpp's grammar-constrained decoder — meaning **schema-valid structured output at generation time**, which is essential for reliable scoring objects. Single-binary, no GPU server ops. |
| **vLLM** | 0.x (current) | High-throughput GPU serving (optional upgrade) | Only if a real GPU box exists and you run many agents concurrently. ~16–35x Ollama's concurrent throughput via PagedAttention + continuous batching. Overkill for single-user v1; keep as a documented upgrade path, not the v1 default. |
| **Qwen3 32B** (or Qwen2.5 72B / Qwen3 72B-class) | latest Ollama tag | Primary reasoning + report-writing model | Qwen3 32B is the strongest dense model you can run at Q4_K_M on a single 24GB card. Qwen 2.5/3 72B-class and Llama 3.3 70B match/exceed 405B-class on instruction-following and context utilization — the exact skills standards-conformance mapping needs. Choose by hardware (see Hardware Guidance below). |
| **Pydantic-AI** | 1.106.0 | Multi-agent orchestration + structured output | The decisive factor for this project: every output (scores, findings, citations, remediation items) must be a **typed, validated object**, not freeform text. Pydantic-AI makes that the default and is provider-neutral — point it at an OpenAI-compatible base_url (Ollama/vLLM) via `OpenAIChatModel` + `OpenAIProvider(base_url=...)`. Lowest abstraction overhead for a comfortable Python scripter; you read agents as plain Python. |
| **LanceDB** | 0.33.0 | Embedded vector store | Embedded (no server, no Docker), columnar, on-disk, supports hybrid (dense+sparse) search and metadata filtering. Perfect for a single-user local tool: the DB is just files alongside the evidence. AnythingLLM ships LanceDB by default for exactly this reason. |
| **Docling** | 2.97.0 | PDF / DOCX / HTML / image parsing | IBM's transformer-based document understanding — currently the most accurate **local, single-engine** table + layout extractor. Handles the messy OT evidence (asset-inventory tables in PDFs, prior-assessment reports, policy docs) and emits a unified structured document you can chunk cleanly. Runs fully offline. |
### Supporting Libraries
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **pypdf** | 6.14.x | Default fast text extraction | **BSD-3-Clause**, pure-Python — the default engine for clean text-based PDFs, shipped in the MIT core. Handles the EVID-03/06/07 acceptance without any extra. |
| **PyMuPDF** | 1.27.x | Optional high-fidelity text engine | Faster/higher-fidelity on some PDFs, but **AGPL-3.0** — kept OUT of the core and installed only via the `[pymupdf]` extra, selected explicitly with `force_engine="pymupdf"`. Imported lazily so the MIT core never imports AGPL code (see NOTICE). |
| **sentence-transformers** | 5.5.x | Run embeddings + rerankers locally | Hosts bge-m3, Qwen3-Embedding, and bge-reranker-v2-m3 with a clean Python API. The retrieval workhorse. |
| **bge-reranker-v2-m3** | latest | Cross-encoder reranking | Always-on in this project. Rerankers give 15–40% precision lift over embeddings alone and measurably boost faithfulness — directly reduces mis-citation of the wrong control. 278M params, cheap on CPU/GPU. |
| **chunking: custom + Docling structure** | — | Standards-aware chunking | Standards docs are hierarchical (function → category → subcategory; control → enhancement). Chunk on **structural boundaries (control/subcategory IDs), not fixed token windows**, and store the control ID (e.g. "PR.IR-01", "SC-7") as metadata for exact-citation retrieval. |
| **ciscoconfparse2** | latest | Firewall/ACL/router config parsing | Purpose-built hierarchical parser for IOS-style configs; far more reliable than regex for ACL/zone analysis. Supplement with vendor-specific parsing for non-Cisco. |
| **pandas** + **openpyxl** | latest | Spreadsheet/CSV asset inventories | Normalize asset inventories and CSV exports into structured records before feeding agents. |
| **lxml / built-in xml** | stdlib/latest | Nessus / Tenable.ot / scanner XML exports | Nessus `.nessus` files are XML; Claroty/Dragos/Tenable.ot exports are typically CSV/XML/JSON — parse structurally, never via LLM, to preserve fidelity. **Use `defusedxml` for all untrusted XML** (XXE / billion-laughs protection on client-supplied files). |
| **python-dateutil** | 2.9.x | Robust parsing of heterogeneous date strings | Normalizing `last_seen` / scan timestamps / inventory dates across vendor export formats. Pure-local, no privacy impact. (Added during Phase 2 planning — confirmed needed for heterogeneous OT evidence date normalization.) |
| **RapidOCR** (or Tesseract) | latest | OCR for scanned PDFs / diagram text | Local OCR for network-diagram labels and scanned documents. RapidOCR integrates with Docling; Tesseract as fallback. **Note:** OCR extracts *text* from diagrams, not topology — see Pitfall in roadmap notes. |
| **SQLModel** | latest | Pydantic + SQLite ORM | Same Pydantic models for LLM I/O *and* persistence. Stores assessments, findings, scores, evidence links in one SQLite file. |
| **HTMX** | 2.x | Frontend interactivity without JS build | Server-rendered partials for upload/run/review flows. Pairs with FastAPI + Jinja2; no Node toolchain to maintain. |
| **Jinja2** | latest | HTML + report templating | Templates for the web UI and for rendering the narrative report (HTML → PDF). |
| **WeasyPrint** (or Typst) | latest | Report → PDF deliverable | Turns the HTML report into a polished client PDF. Typst is an alternative for finer typographic control. |
### Development Tools
| Tool | Purpose | Notes |
|------|---------|-------|
| **uv** | Python env + dependency management | Fast, lockfile-based, the current default for new Python projects in 2025/2026. Use over pip/poetry. |
| **ruff** | Lint + format | Single fast tool replacing flake8/black/isort. |
| **pytest** + **pytest-asyncio** | Testing (agents are async) | Test parsing and scoring deterministically; mock the LLM for unit tests, use a small local model for integration tests. |
| **logfire** (optional) | Pydantic-AI observability | First-party tracing for Pydantic-AI agents. Local/self-host mode keeps data on-machine; useful for debugging agent reasoning chains. Verify self-host config before relying on it given the privacy constraint. |
## Installation
# Environment (uv)
# Core
# OCR (one of)
# Dev
# LLM runtime (system install, not pip)
#   macOS/Linux: install Ollama from ollama.com, then:
## Hardware Guidance (the #1 risk — be honest)
| Hardware | Realistic model | Quant | Expected speed | Suitability for dense standards reasoning |
|----------|-----------------|-------|----------------|-------------------------------------------|
| 12–16GB GPU (e.g. RTX 4070/4080) | Qwen3 14B / Gemma 3 12B / Qwen3 30B-A3B (MoE) | Q4 | fast | **Marginal.** OK for extraction + drafting; weaker on multi-clause conformance logic. RAG + reranking become essential to compensate. |
| 24GB GPU (RTX 4090 / 3090) | **Qwen3 32B** / deepseek-r1:32b | Q4_K_M | usable | **Good.** Best single-card sweet spot. Strong instruction-following; pair with strong retrieval. |
| 48GB+ GPU (dual 24GB / A6000 / A100 40GB) | **Llama 3.3 70B / Qwen 2.5–3 72B** | Q4 (~42–48GB) | usable | **Best local quality.** 70B-class matches/exceeds 405B on instruction-following + context use. The target tier for a defensible deliverable. |
| Mac M4 Max 128GB (or M3/M4 Ultra) | 70B-class | Q4_K_M | ~15–23 tok/s (MLX faster than Ollama by 30–50%) | **Best portable option.** A consultant's MacBook Pro M4 Max 128GB runs 70B-class locally — strongly consider this as the reference target machine. |
| CPU-only / <12GB | 7–8B | Q4 | slow | **Not recommended** for the conformance-reasoning agents. Acceptable only for extraction/embedding. |
- Even 70B local models are **weaker than frontier API models** at dense, citation-heavy standards reasoning. The PROJECT.md mitigation is correct and load-bearing: **strong RAG + reranking + structured prompting + human-in-the-loop review are not optional.** Treat the model as a drafting + mapping assistant, not an autonomous auditor.
- Budget RAM/VRAM headroom beyond the model weights for the **KV cache** (grows with context length) — long standards chunks + evidence eat context fast.
- On Apple Silicon, **MLX** is ~30–50% faster than Ollama/llama.cpp for the same model. v1 should ship on Ollama for portability; document MLX (via `mlx-lm`, or LM Studio's MLX backend) as a Mac-specific speed upgrade.
## Model Notes (citation grounding)
- **Command R 35B** is notable as one of the few local models with **built-in inline citation grounding** (returns source references rather than hallucinating them). Worth A/B testing for the report/citation agent specifically, even if Qwen/Llama remain the primary reasoners. (MEDIUM confidence — verify current behavior.)
- For OT/ICS terminology (Modbus, DNP3, Purdue levels) no model is domain-tuned out of the box; rely on RAG over the standards + a domain glossary in the system prompt rather than expecting the model to know NIST 800-53 / CSF control IDs.
## Alternatives Considered
| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Ollama | **vLLM** | You have a dedicated GPU server and run many agents concurrently / need max throughput. Not for single-user laptop v1. |
| Ollama | **LM Studio** | You want a GUI for model management on Mac and prefer its MLX backend; good for experimentation, less scriptable than Ollama for an automated pipeline. |
| Ollama | **llama.cpp direct** | Embedded/weird-hardware deployment or you need a quant/feature Ollama hasn't exposed yet. More setup friction. |
| Pydantic-AI | **LangGraph** (1.2.x) | You need explicit graph state machines, durable checkpoints, and human-in-the-loop interrupts as first-class primitives — plausibly valuable later for a long, resumable assessment workflow. Heavier; revisit at a later milestone if the workflow gets complex. |
| Pydantic-AI | **CrewAI** | You want role/goal/backstory "crew" abstractions out of the box and explicit Ollama/vLLM provider support. Faster to a demo; less type-safe and more magic than Pydantic-AI. |
| LanceDB | **Qdrant** | You exceed ~100K+ chunks, want server-grade snapshots/replication, or go multi-user. Runs as one Docker container — clean upgrade path. Overkill for v1. |
| LanceDB | **Chroma** (1.5.x) | Simplest possible API for prototyping; widely used (Open WebUI default). LanceDB preferred for on-disk efficiency + hybrid search at scale. |
| bge-m3 | **Qwen3-Embedding-0.6B/4B** | Best raw MTEB scores + flexible dimensionality; use if eval shows a measurable retrieval gain on your standards corpus. Re-indexing required to switch. |
| Docling | **Unstructured** | You want a broad ingestion pipeline with many connectors — but its local OSS build underperforms its cloud API, and cloud is off-limits here. Docling wins for local accuracy. |
| FastAPI+HTMX | **Reflex** (0.9.x) | You strongly prefer pure-Python (no HTML templates) and foresee rich interactivity; transpiles to FastAPI+React. Trade-off: a heavier framework abstraction to learn/maintain. |
| FastAPI+HTMX | **Streamlit** (1.58.x) | You want the absolute fastest path to a working UI and accept that it gets awkward as the app grows (multi-page review, persistent state). Good for an early internal prototype. |
## What NOT to Use
| Avoid | Why | Use Instead |
|-------|-----|-------------|
| Any cloud/API LLM (OpenAI, Anthropic, Gemini) on client data | Violates the non-negotiable privacy constraint — OT client data must never leave the machine | Strictly local Ollama/vLLM |
| LlamaParse / Unstructured Cloud / hosted OCR | Hosted = client documents leave the machine | Docling + PyMuPDF + local OCR (RapidOCR/Tesseract) |
| LLM-based parsing of scanner exports / configs | Nessus/Tenable.ot/Claroty/Dragos exports and ACLs are structured; LLM parsing loses fidelity and hallucinates | Deterministic parsers (lxml, pandas, ciscoconfparse2); feed *parsed records* to the LLM |
| 7–8B models for the conformance-reasoning agents | Too weak for dense multi-clause standards mapping; produces confident-but-wrong citations | 32B minimum, 70B-class preferred |
| Gradio | Narrowly an ML-demo tool; lacks general app features (multi-page, auth, persistent workflows) | FastAPI+HTMX or Reflex |
| Streamlit for the *production* tool | Architecture fights you as complexity grows (state, multi-page review) | FastAPI+HTMX (Streamlit OK for a throwaway prototype only) |
| Fixed-token chunking of standards docs | Splits requirements mid-clause; destroys citation precision | Structure-aware chunking on requirement/clause boundaries with clause-ID metadata |
| LangChain (the monolith) | Heavy, churny abstraction surface for a single-user tool | Pydantic-AI (or LangGraph if you specifically need graph state) |
## Stack Patterns by Variant
- Ship on Ollama for v1; document `mlx-lm` / LM Studio MLX backend as a 30–50% speed upgrade.
- Use 70B-class at Q4_K_M as the primary reasoner.
- Primary model = Qwen3 32B Q4_K_M.
- Lean harder on RAG + reranking + human review to offset the smaller model.
- Swap Ollama → vLLM behind the same OpenAI-compatible interface (Pydantic-AI config change only).
- Consider running multiple agents truly concurrently.
- Swap LanceDB → Qdrant (single Docker container, Python client). Keep the same embedding + reranker.
## Version Compatibility
| Package | Compatible With | Notes |
|---------|-----------------|-------|
| pydantic-ai 1.106.x | Ollama 0.6.x via OpenAI-compatible endpoint | Use `OpenAIChatModel('qwen3:32b', provider=OpenAIProvider(base_url='http://localhost:11434/v1', api_key='ollama'))`. Native structured output relies on Ollama ≥0.5.0 json_schema enforcement. |
| Ollama ≥0.5.0 | Pydantic-AI NativeOutput | Grammar-constrained JSON via llama.cpp ensures schema-valid scoring objects at generation time. Pin Ollama ≥0.6.x. |
| Docling 2.97.x | RapidOCR / Python 3.10+ | OCR engine pulled as optional dependency; verify model downloads happen once and are cached for offline use. |
| sentence-transformers 5.5.x | bge-m3, bge-reranker-v2-m3, Qwen3-Embedding | All run locally; first run downloads weights — pre-cache for an air-gapped assessor machine. |
| LanceDB 0.33.x | Python 3.10+ | Embedded; no server. Re-index required if you change the embedding model. |
| PyMuPDF 1.27.x | — | **AGPL-3.0** — optional `[pymupdf]` extra only; the MIT core defaults to pypdf (BSD) and never imports PyMuPDF. Installing the extra brings AGPL into your environment (see NOTICE). |
| pypdf 6.14.x | Python 3.14 | BSD-3-Clause, pure-Python — default PDF text engine in the core. |
## Sources
- PyPI JSON API — verified current versions: pydantic-ai 1.106.0, langgraph 1.2.4, docling 2.97.0, chromadb 1.5.9, lancedb 0.33.0, sentence-transformers 5.5.1, fastapi 0.136.3, streamlit 1.58.0, reflex 0.9.4, pymupdf 1.27.2.3 (HIGH)
- [Pydantic AI — OpenAI/Ollama models docs](https://pydantic.dev/docs/ai/models/openai/) — local OpenAI-compatible config, OpenAIProvider base_url pattern (HIGH)
- [Pydantic AI docs](https://ai.pydantic.dev/) + [GitHub](https://github.com/pydantic/pydantic-ai) — structured output as default, provider-neutral, Ollama ≥0.5.0 json_schema enforcement (HIGH)
- [Red Hat — vLLM vs Ollama](https://www.redhat.com/en/topics/ai/vllm-vs-ollama) + [Red Hat Developer — vLLM or llama.cpp](https://developers.redhat.com/articles/2025/09/30/vllm-or-llamacpp-choosing-right-llm-inference-engine-your-use-case) — runtime tradeoffs, throughput (MEDIUM-HIGH)
- [Ollama vs LM Studio vs vLLM vs llama.cpp vs MLX 2026](https://codersera.com/blog/ollama-vs-lm-studio-vs-vllm-vs-llama-cpp-vs-mlx-2026/) — runtime roles, ecosystem fit (MEDIUM)
- [Best Local LLMs for RAG 2026 (InsiderLLM)](https://insiderllm.com/guides/best-local-llms-rag/) + [Ollama VRAM Guide](https://localllm.in/blog/ollama-vram-requirements-for-local-llms) — model/VRAM tradeoffs, Command R citation grounding (MEDIUM)
- [Qwen3 Technical Report (arXiv 2505.09388)](https://arxiv.org/pdf/2505.09388) + [Artificial Analysis comparisons](https://artificialanalysis.ai/) — Qwen3 32B/235B vs Llama 3.3 70B reasoning (MEDIUM-HIGH)
- [M4 Max 128GB local LLM benchmarks (willitrunai)](https://willitrunai.com/macs/m4-max-128gb) + [InsiderLLM M4 Max/Ultra](https://insiderllm.com/guides/m4-max-ultra-local-llms-apple-silicon/) — Apple Silicon 70B tok/s, MLX advantage (MEDIUM)
- [Best Embedding Models for Local RAG 2026 (PromptQuorum)](https://www.promptquorum.com/power-local-llm/best-embedding-models-local-rag-2026) + [Milvus embedding guide](https://milvus.io/blog/choose-embedding-model-rag-2026.md) — bge-m3, Qwen3-Embedding, vector store selection (MEDIUM)
- [Top 5 Reranking Models (MachineLearningMastery)](https://machinelearningmastery.com/top-5-reranking-models-to-improve-rag-results/) + [Reranker benchmark (AIMultiple)](https://aimultiple.com/rerankers) — bge-reranker-v2-m3 as default, precision lift (MEDIUM)
- [Best PDF extraction Python 2026 (pdfmux)](https://pdfmux.com/blog/best-pdf-extraction-library-python/) + [Unstract PDF library evaluation](https://unstract.com/blog/evaluating-python-pdf-to-text-libraries/) + [arXiv 2410.09871 PDF parsing study](https://arxiv.org/html/2410.09871v1) — Docling vs PyMuPDF vs Unstructured (MEDIUM-HIGH)
- [AI Agent Framework comparison (Speakeasy)](https://www.speakeasy.com/blog/ai-agent-framework-comparison) + [2026 Decision Guide (dev.to)](https://dev.to/linou518/the-2026-ai-agent-framework-decision-guide-langgraph-vs-crewai-vs-pydantic-ai-b2h) — LangGraph vs CrewAI vs Pydantic-AI for local models (MEDIUM)
- [Top Python Web Frameworks 2026 (Reflex)](https://reflex.dev/blog/2026-01-09-top-python-web-frameworks-2026/) — FastAPI/Streamlit/Reflex/Gradio tradeoffs (MEDIUM; vendor source, cross-checked)
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
