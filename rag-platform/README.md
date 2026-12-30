# RAG Platform

An enterprise-style assistant that answers HR questions from company documents. It's built without a RAG framework, one stage at a time, to learn how each part works. The company and its data are fictional.

**Today:** generation and citations are being completed over the validated retrieval pipeline.
**Next:** complete M11 Generation and M12 Citations, then add a small orchestration layer before expanding into agent workflows.

```mermaid
flowchart LR
  D["Documents"] --> I["Load, parse, chunk, embed"] --> X[("Vector + keyword index")]
  Q["Question"] --> U["Understand"] --> H["Hybrid search"] --> R["Rerank"] --> C["Build context"] --> G["Generate answer"] --> V["Resolve citations"]
  X --> H
  F["API Facade"] --> O["Query Orchestrator"]
  O --> A["RAG Capability Adapter"]
  A --> U
  A --> H
  A --> R
  A --> C
  A --> G
  A --> V
  T["Future TypeScript Agent Runtime"] -. "calls Python RAG API" .-> F
  classDef done fill:#E7F6EE,stroke:#2C8C5A,color:#0F3D26
  classDef todo fill:#FFFFFF,stroke:#8A94A3,color:#4B5563,stroke-dasharray:5 4
  class D,I,X,U,H,R,C done
  class G,V,F,O,A,T todo
```

*Green is implemented in the current RAG pipeline; dashed is planned or under active development.*

## Where agents come in

**When:** Stage 5, after answers are cited, measured and access-controlled. An agent repeats retrieval many times, so any weakness in it gets multiplied. The measurements also show whether an agent beats the simpler fixed pipeline.

**Where:** in TypeScript, in [`ts-agent-runtime`](../ts-agent-runtime), which already holds the first type definitions. Python keeps the RAG pipeline, and the agent calls it through the query API.

**Which questions need one:**

| Question | Handled by |
|---|---|
| "How many days can I work remotely in India?" | RAG pipeline: one lookup |
| "How much leave do I have left?" | Rules engine: an exact calculation |
| "Compare notice periods in Germany and India for someone with 6 years' service" | Agent: several lookups plus rules |

## Roadmap

✅ done · 🔵 current stage · 🟡 next planned · ⬜ planned

| Stage | Outcome | Milestones | Status |
|---|---|---|---|
| **1. Foundation and ingestion** | Documents become clean, traceable chunks | M0–M3.8 | ✅ |
| **2. Retrieval** | The right passages for a question | M4–M10 | ✅ |
| **3. Grounded answers and orchestration foundation** | Cited answers, measured quality, stable query execution contract | M10.5, M13–M14, M11–M12, **M12.99**, M15–M18 | 🔵 |
| **4. Production readiness** | Secure, observable, reliable | M19–M24 | ⬜ |
| **5. Agents** | Multi-step questions and actions | M25–M36 | ⬜ |
| **6. Demo** | A walkthrough anyone can follow | M37–M39 | ⬜ |

Milestones are listed in build order, so some numbers appear out of sequence. The [delivery plan](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/planning/PLANNING.md) breaks each one into stories and tasks.

### Stage 1: Foundation and ingestion ✅

| Milestone | Area | What it covers |
|---|---|---|
| **M0.1** | Project and environment | Python and TypeScript structure, uv, tooling |
| **M0.2** | Domain models | Entities, document identity, contracts |
| **M1** | Sources and connectors | Source abstraction, file connector |
| **M2** | Parsing | PDF, Markdown, text |
| **M3** | Chunking | Recursive splitting with overlap |
| **M3.5** | Test data | Fictional HR documents, retrieval metrics |
| **M3.6–M3.7** | Logging | Structured logs with request IDs |
| **M3.8** | Ingestion pipeline | Scripts to run each step |

*Later:* web, database and cloud connectors; HTML, DOCX and table parsing.

### Stage 2: Retrieval ✅

| Milestone | Area | What it covers |
|---|---|---|
| **M4** | Embeddings and vector store | bge-small-en-v1.5, ChromaDB |
| **M5** | Indexing | Vector and keyword indexes, incremental updates |
| **M6** | Query API | FastAPI endpoint, validation |
| **M7** | Query understanding | Rules first, LLM for complex questions |
| **M8** | Hybrid retrieval | Vector + BM25, combined with rank fusion |
| **M9** | Reranking | Cross-encoder |
| **M10** | Context assembly | Remove repeats, order, fit the token budget |

### Stage 3: Grounded answers and orchestration 🔵

Measurement starts before generation, so every later change can be compared with a baseline. Repo clean-up and automated checks (CI) run alongside this stage.

| Order | Milestone | Area | What it covers |
|---|---|---|---|
| 1 | **M10.5** *(new)* | Retrieval fixes | Stable IDs, full source details in retrieval results, reranking with improved query |
| 2 | **M11** | Generation | Prompts, LLM answers; streaming is deferred to later API/event work |
| 3 | **M12** | Citations | Source for claims, citation resolution, abstention when evidence is insufficient |
| 4 | **M12.99** *(new)* | Query orchestration | API facade + modular in-process orchestrator + thin RAG capability adapter; typed execution context, normalized outcomes and structured stage logs |
| 5 | **M13** | Golden set and evaluation runner | Questions with known correct passages |
| 6 | **M14** | Retrieval evaluation | Baseline for vector, keyword, hybrid and reranked search |
| 7 | **M15** | Grounding evaluation | Are answers supported by the sources? |
| 8 | **M16** | Failure analysis | Sort errors into retrieval, generation or data problems |
| 9 | **M17** | Experiments | Compare chunking and retrieval settings |
| 10 | **M18** | Feedback | Collect user ratings and turn them into test cases |

**M12.99 scope:** a minimal, synchronous, in-process RAG orchestrator. It coordinates existing stages and does not absorb retrieval, reranking, context assembly, generation or citation algorithms. The API facade owns HTTP concerns; the orchestrator owns execution coordination and normalized outcomes. Workflow engines, agent routing, durable runs, session memory and streaming are deferred.

**Done when:** the RAG lifecycle is invoked through stable contracts; request/execution IDs and stage metadata propagate; errors are normalized without unsafe fallback or fabricated answers; unit, integration and API regression tests pass; docs and roadmap are updated.

### Stage 4: Production readiness ⬜

| Order | Milestone | Area | What it covers |
|---|---|---|---|
| 1 | **M19** | Observability | Traces, token use and cost per request |
| 2 | **M20** | Reliability | Timeouts, retries, fallbacks |
| 3 | **M21** | Performance and cost | Speed, caching, cost per answer |
| 4 | **M22** | Security and access control | People only see what their role allows; prompt-injection tests |
| Later | **M23** | Deployment and scaling | Docker Compose first; larger scale as a design exercise |
| Later | **M24** | Multi-tenancy and governance | Tenant isolation, audit, data lifecycle |

**Done when:** no restricted document appears in any access test. M22 and M19 must be finished before Stage 5; the rest can run alongside it.

### Stage 5: Agents ⬜

| Order | Milestone | Area | What it covers |
|---|---|---|---|
| 1 | **M25** | TypeScript API | Typed client for the Python RAG service |
| 2 | **M26** | Session and state | Follow-up questions, runs that survive a restart |
| 3 | **M27** | Tool abstraction | Typed tools, marked as read or write |
| 4 | **M27.5** *(new)* | Rules engine tool | Exact leave, notice and holiday calculations by country |
| 5 | **M28** | Agent runtime | Plan, act, observe loop with step, time and cost limits |
| 6 | **M28.5** *(new)* | Model providers | At least two LLM providers, with fallback |
| 7 | **M29–M30** | Planning and routing | Choose between RAG, a tool or the full agent |
| 8 | **M31** | RAG as a tool | The pipeline becomes the agent's first tool |
| 9 | **M32** | Action tools | For example, submit a leave request |
| 10 | **M32.5** *(new)* | Code tool | Run generated code in a locked-down sandbox |
| 11 | **M33** | Guardrails and authorization | Permission checks and human approval for write actions |
| 12 | **M33.5** *(new)* | Agent evaluation | Agent against fixed pipeline: accuracy, cost, speed, safety |
| 13 | **M34** | Streaming | Live progress and answers |
| 14 | **M35** | MCP | Share the tools through a standard protocol |
| Stretch | **M36** | Multi-agent and A2A | Only if one agent proves not to be enough |

**Done when:** a report shows which questions the agent answers better than the fixed pipeline, and at what cost.

### Stage 6: Demo ⬜

| Milestone | Area | What it covers |
|---|---|---|
| **M37** | End-to-end demo | Chat interface and a short walkthrough |
| **M38** | Evaluation report | Results in one place |
| **M39** | Architecture review | What worked, what didn't, what would change at scale |

## Run it

You need Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/1.ingest_documents.py
uv run python scripts/2.0.chunk_documents.py
uv run python scripts/5.0.index_documents.py
uv run uvicorn rag_platform.api:app --reload
```

Open http://127.0.0.1:8000/docs to try a question. More detail: [running the pipelines](scripts/0.how%20to%20run%20the%20pipelines.md) and [running the API](scripts/00.running_the_api.md).

## Design docs

In [kr-tech-docs](https://github.com/kashyap-r/kr-tech-docs/tree/main/projects/rag-platform): how each stage works, the decisions behind it, and the detailed delivery plan.

- [M12.99 Query Orchestration Architecture](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/architecture/M12.99-query-orchestration-architecture.md)
- [M12.99 Query Orchestration ADR](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/decisions/M12.99-query-orchestration-ADR.md)
