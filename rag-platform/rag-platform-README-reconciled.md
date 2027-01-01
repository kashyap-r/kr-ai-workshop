# RAG Platform

An enterprise-style assistant that answers HR questions from company
documents. It is built without a RAG framework, one stage at a time, to
make the retrieval, grounding and orchestration mechanics explicit. The
company and its data are fictional.

**Current state:** the synchronous RAG query pipeline, answer
generation, citation resolution and M12.99 query orchestration are
implemented. M12.99 is a deterministic, in-process orchestration layer
around the existing RAG `QueryService`.

**Next:** M13 builds a versioned golden set of questions with known
supporting passages. M14 uses that dataset to measure retrieval quality
and establish comparable baselines.

``` mermaid
flowchart LR
  D["Documents"] --> I["Load, parse, chunk, embed"] --> X[("Vector + keyword index")]
  Q["Question"] --> F["API Facade"] --> O["Query Orchestrator"] --> A["RAG Capability Adapter"]
  A --> U["Understand"] --> H["Hybrid search"] --> R["Rerank"] --> C["Build context"] --> G["Generate answer"] --> V["Resolve citations"]
  X --> H
  T["Future TypeScript Agent Runtime"] -. "calls Python RAG API" .-> F
  classDef done fill:#E7F6EE,stroke:#2C8C5A,color:#0F3D26
  class D,I,X,F,O,A,U,H,R,C,G,V done
  class T todo
```

*The Python API facade, query orchestrator, RAG adapter and RAG pipeline
through citation resolution are implemented. The TypeScript agent
runtime is future work.*

## Where agents come in

**When:** after the fixed pipeline is measured and access-controlled. An
agent may repeat retrieval many times, so weaknesses in retrieval or
grounding can compound. Evaluation should show whether an agent improves
on the simpler fixed pipeline.

**Where:** in TypeScript, in [`ts-agent-runtime`](../ts-agent-runtime).
Python retains the RAG pipeline and exposes it through the query API.

**Which questions need one:**

  -----------------------------------------------------------------------
  Question                            Handled by
  ----------------------------------- -----------------------------------
  "How many days can I work remotely  RAG pipeline: one lookup
  in India?"                          

  "How much leave do I have left?"    Rules engine: an exact calculation

  "Compare notice periods in Germany  Agent: several lookups plus rules
  and India for someone with 6 years' 
  service"                            
  -----------------------------------------------------------------------

## Roadmap

✅ done · 🔵 current stage · 🟡 next planned · ⬜ planned

  -----------------------------------------------------------------------
  Stage             Outcome           Milestones        Status
  ----------------- ----------------- ----------------- -----------------
  **1. Foundation   Documents become  M0--M3.8          ✅
  and ingestion**   clean, traceable                    
                    chunks                              

  **2. Retrieval**  The right         M4--M10           ✅
                    passages for a                      
                    question                            

  **3. Grounded     Cited answers,    M11--M18          🔵
  answers,          stable query                        
  orchestration and execution,                          
  evaluation**      measured quality                    

  **4. Production   Secure,           M19--M24          ⬜
  readiness**       observable,                         
                    reliable                            

  **5. Agents**     Multi-step        M25--M36          ⬜
                    questions and                       
                    actions                             

  **6. Demo**       A walkthrough     M37--M39          ⬜
                    anyone can follow                   
  -----------------------------------------------------------------------

Milestones are listed in delivery order where useful; milestone numbers
may therefore appear out of sequence. The [delivery
plan](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/planning/PLANNING.md)
breaks the work into epics, stories and tasks.

### Stage 1: Foundation and ingestion ✅

  -----------------------------------------------------------------------
  Milestone               Area                    What it covers
  ----------------------- ----------------------- -----------------------
  **M0.1**                Project and environment Python and TypeScript
                                                  structure, uv, tooling

  **M0.2**                Domain models           Entities, document
                                                  identity, contracts

  **M1**                  Sources and connectors  Source abstraction,
                                                  file connector

  **M2**                  Parsing                 PDF, Markdown, text

  **M3**                  Chunking                Recursive splitting
                                                  with overlap

  **M3.5**                Test data               Fictional HR documents

  **M3.6--M3.7**          Logging                 Structured logs

  **M3.8**                Ingestion pipeline      Scripts to run each
                                                  step
  -----------------------------------------------------------------------

### Stage 2: Retrieval ✅

  -----------------------------------------------------------------------
  Milestone               Area                    What it covers
  ----------------------- ----------------------- -----------------------
  **M4**                  Embeddings and vector   Embedding models,
                          store                   ChromaDB

  **M5**                  Indexing                Vector and keyword
                                                  indexes, incremental
                                                  updates

  **M6**                  Query API               FastAPI endpoint,
                                                  validation

  **M7**                  Query understanding     Rules first, LLM for
                                                  complex questions

  **M8**                  Hybrid retrieval        Vector + BM25, combined
                                                  with rank fusion

  **M9**                  Reranking               Cross-encoder

  **M10**                 Context assembly        Remove repeats, order,
                                                  fit the token budget
  -----------------------------------------------------------------------

### Stage 3: Grounded answers, orchestration and evaluation 🔵

The generation and citation path is implemented. The next work is to
establish a reusable evaluation dataset and then measure retrieval and
answer quality against it.

  -------------------------------------------------------------------------------
  Order          Milestone      Area            What it covers     Status
  -------------- -------------- --------------- ------------------ --------------
  1              **M11**        Generation      Provider-neutral   ✅
                                                generation         
                                                integration and    
                                                answer             
                                                construction       

  2              **M12**        Citations       Citation           ✅
                                                validation,        
                                                resolution and     
                                                source attribution 

  3              **M12.99**     Query           API facade,        ✅
                                orchestration   synchronous        
                                                in-process         
                                                orchestrator, RAG  
                                                adapter, execution 
                                                context and        
                                                normalized         
                                                outcomes           

  4              **M13**        Golden set and  Versioned          🟡
                                evaluation      questions with     
                                dataset         known relevant     
                                                evidence           
                                                spans/passages     

  5              **M14**        Retrieval       Evaluation runner, ⬜
                                evaluation      retrieval metrics  
                                                and variant        
                                                baselines          

  6              **M15**        Grounding       Are generated      ⬜
                                evaluation      answers supported  
                                                by their sources?  

  7              **M16**        Failure         Classify           ⬜
                                analysis        retrieval,         
                                                context,           
                                                generation and     
                                                data failures      

  8              **M17**        Experiments     Compare chunking   ⬜
                                                and retrieval      
                                                settings           

  9              **M18**        Feedback        Collect user       ⬜
                                                ratings and turn   
                                                reviewed feedback  
                                                into test cases    
  -------------------------------------------------------------------------------

**M12.99 implementation:** the API facade owns HTTP validation, request
lifecycle, request IDs, response mapping and serialization. The
in-process orchestrator builds a deterministic RAG execution plan,
invokes the capability adapter and returns a normalized terminal
outcome. The adapter delegates to the existing `QueryService`; it does
not reimplement retrieval, reranking, context assembly, generation or
citation logic.

**M12.99 boundaries and known limitations:** - Execution is synchronous,
deterministic and in-process. There is no workflow engine, agent
routing, durable run state, session memory, streaming orchestration, MCP
or A2A. - Request and execution correlation is available at the
API/orchestration boundary. Existing internal `QueryService` stage logs
do not yet carry both identifiers; full stage-level propagation is
deferred to M19. - `tenant_id` and `principal_id` are currently unset by
the API. The execution context is not an authorization mechanism;
trusted identity extraction and authoritative tenant/ACL enforcement
remain future security work. - The execution context is request-scoped
metadata, not conversational memory. - Outcomes are terminal
(`SUCCEEDED` or `FAILED`) in the synchronous implementation. `PENDING`
and `RUNNING` are lifecycle enum values, not returned terminal outcomes.

**M13 / M14 boundary:** M13 owns the versioned golden dataset:
questions, tags and labels pointing to known evidence (currently planned
as `(doc_path, quote)` spans), plus schema validation and a
loader/resolver. M14 consumes that dataset to run retrieval variants and
report metrics such as Recall@k, MRR, nDCG and latency. Do not fold the
M14 harness or baseline runs into M13.

### Stage 4: Production readiness ⬜

  ------------------------------------------------------------------------
  Order             Milestone         Area              What it covers
  ----------------- ----------------- ----------------- ------------------
  1                 **M19**           Observability     Traces,
                                                        stage-level
                                                        correlation, token
                                                        use and cost per
                                                        request

  2                 **M20**           Reliability       Timeouts, retries,
                                                        fallbacks

  3                 **M21**           Performance and   Speed, caching,
                                      cost              cost per answer

  4                 **M22**           Security and      People only see
                                      access control    what their role
                                                        allows;
                                                        prompt-injection
                                                        tests

  Later             **M23**           Deployment and    Docker Compose
                                      scaling           first; larger
                                                        scale as a design
                                                        exercise

  Later             **M24**           Multi-tenancy and Tenant isolation,
                                      governance        audit, data
                                                        lifecycle
  ------------------------------------------------------------------------

Access control must be authoritative and fail closed. Request metadata
alone must never be treated as proof of identity or permission.

### Stage 5: Agents ⬜

  -----------------------------------------------------------------------
  Order             Milestone         Area              What it covers
  ----------------- ----------------- ----------------- -----------------
  1                 **M25**           TypeScript API    Typed client for
                                                        the Python RAG
                                                        service

  2                 **M26**           Session and state Follow-up
                                                        questions, runs
                                                        that survive a
                                                        restart

  3                 **M27**           Tool abstraction  Typed tools,
                                                        marked as read or
                                                        write

  4                 **M27.5**         Rules engine tool Exact leave,
                                                        notice and
                                                        holiday
                                                        calculations by
                                                        country

  5                 **M28**           Agent runtime     Plan, act,
                                                        observe loop with
                                                        step, time and
                                                        cost limits

  6                 **M28.5**         Model providers   At least two LLM
                                                        providers, with
                                                        fallback

  7                 **M29--M30**      Planning and      Choose between
                                      routing           RAG, a tool or
                                                        the full agent

  8                 **M31**           RAG as a tool     The pipeline
                                                        becomes the
                                                        agent's first
                                                        tool

  9                 **M32**           Action tools      For example,
                                                        submit a leave
                                                        request

  10                **M32.5**         Code tool         Run generated
                                                        code in a
                                                        locked-down
                                                        sandbox

  11                **M33**           Guardrails and    Permission checks
                                      authorization     and human
                                                        approval for
                                                        write actions

  12                **M33.5**         Agent evaluation  Agent against
                                                        fixed pipeline:
                                                        accuracy, cost,
                                                        speed, safety

  13                **M34**           Streaming         Live progress and
                                                        answers

  14                **M35**           MCP               Share the tools
                                                        through a
                                                        standard protocol

  Stretch           **M36**           Multi-agent and   Only if one agent
                                      A2A               proves not to be
                                                        enough
  -----------------------------------------------------------------------

### Stage 6: Demo ⬜

  -----------------------------------------------------------------------
  Milestone               Area                    What it covers
  ----------------------- ----------------------- -----------------------
  **M37**                 End-to-end demo         Chat interface and a
                                                  short walkthrough

  **M38**                 Evaluation report       Results in one place

  **M39**                 Architecture review     What worked, what
                                                  didn't, what would
                                                  change at scale
  -----------------------------------------------------------------------

## Run it

You need Python 3.14 and [uv](https://docs.astral.sh/uv/).

``` bash
uv sync
uv run python scripts/1.ingest_documents.py
uv run python scripts/2.0.chunk_documents.py
uv run python scripts/5.0.index_documents.py
uv run uvicorn rag_platform.api:app --reload
```

Open http://127.0.0.1:8000/docs to try a question. More detail: [running
the pipelines](scripts/0.how%20to%20run%20the%20pipelines.md) and
[running the API](scripts/00.running_the_api.md).

## Design docs

In
[kr-tech-docs](https://github.com/kashyap-r/kr-tech-docs/tree/main/projects/rag-platform):
architecture, decisions, deep dives and the detailed delivery plan.

-   [M12.99 Query Orchestration
    Architecture](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/architecture/M12.99-query-orchestration-architecture.md)
-   [M12.99 Query Orchestration
    ADR](https://github.com/kashyap-r/kr-tech-docs/blob/main/projects/rag-platform/decisions/M12.99-query-orchestration-ADR.md)
