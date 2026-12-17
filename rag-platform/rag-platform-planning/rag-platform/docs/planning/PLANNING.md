# RAG Platform: Planning and Delivery

This document records **how the project is planned and delivered**: the goals, how work is broken down, how the plan changed and why, and the full epic → story → task → subtask breakdown.

| | |
|---|---|
| **Live tracker** | GitHub Issues (label `project:rag-platform`) and the "RAG Platform: Delivery" Project board |
| **Source of the breakdown** | [`plan.yaml`](plan.yaml), synced to GitHub and rendered below with [`scripts/planning/plan.py`](../../scripts/planning/plan.py) |
| **Decisions** | ADRs in [`docs/decisions/`](../decisions/), deep dives in `docs/deep-dives/` |
| **Last re-plan** | Nov 2026 (after the code and design review) |

---

## 1. Goal and scope

**Goal.** An enterprise-style knowledge assistant over a synthetic, multi-country HR corpus (ZCompanyLLC: Sweden HQ, Germany, India; policies, contracts, employee profiles, leave records, HR notes, holiday calendars, jurisdiction rules). It should answer questions **with citations**, **respect who is asking**, compute rule-based answers **deterministically**, and use **agents** where they measurably beat a fixed workflow.

**Quality bar.** Typed contracts (`mypy --strict`), tests for every behaviour, an ADR for every significant decision, and **numbers from a golden set behind every claim**.

**Out of scope.** A production deployment (docker-compose is the target), Kubernetes beyond a sketch, a polished UI, and real personal data.

---

## 2. How work is planned

### 2.1 Hierarchy

| Level | What it is | Size | Lives in |
|---|---|---|---|
| **Milestone** | A slice that ends in a demonstrable, measured outcome | 1–2 weeks | GitHub milestone |
| **Epic** | An outcome-sized body of work (goal + why) | several stories | Issue `type:epic` |
| **Story** | A user-visible capability with acceptance criteria ("As a … I want … so that …") | S–L | Sub-issue of the epic, `type:story` |
| **Spike** | A time-boxed deep dive that ends in a decision (doc + notebook + decision-log entry) | M | Sub-issue, `type:spike` |
| **Task** | A concrete engineering change, usually one PR | XS–M | Sub-issue of the story, `type:task` |
| **Subtask** | A step inside a task | n/a | Checklist in the task issue |

### 2.2 Conventions

- **IDs are permanent** (`E03`, `E03.S02`, `E03.S02.T01`) and appear in issue titles, so the plan, the issues and the PRs line up.
- **Labels:** `type:*`, priority `P0`–`P2`, relative size `size:XS`–`XL`, and `area:*` (ingestion, retrieval, eval, generation, security, agents, providers, infra, ui, docs).
- **Definition of Ready (story):** goal, acceptance criteria, size, and dependencies known.
- **Definition of Done (task):** tests added, `mypy --strict` + `ruff` clean, docs/ADR updated if behaviour changed, PR says `Closes #<issue>`.
- **Measured, not assumed:** any change that claims a quality, latency or cost effect cites a run of the eval harness (from S1 onward).

### 2.3 Plan-as-code workflow

```
edit docs/planning/plan.yaml
uv run scripts/planning/plan.py validate          # structure, ids, milestones, labels
uv run scripts/planning/plan.py sync --dry-run    # preview
uv run scripts/planning/plan.py sync --project    # create missing issues, link sub-issues, add to board
```

`sync` only **adds**. It never edits an issue that already exists, so after the first sync **GitHub is the live source of status**. Use the YAML to add new epics, stories and tasks (new IDs at the end; never renumber) and to record re-plans. When an item's status changes in GitHub, update `status:` in the YAML at milestone boundaries and run `render`, so this document stays a faithful record.

---

## 3. How the plan evolved

### Phase 1: Milestone plan M0–M25 (Sep 2026)

The project started from a 26-milestone plan that followed the RAG pipeline end to end, from engineering foundation (M0) through generation, evaluation, security, operations, and finally agents (M25). M0–M10 were built between **6 and 23 Sep 2026**:

| Dates (from git history) | Delivered |
|---|---|
| 6 Sep | Scaffold, domain contracts, document identity model, source abstraction, connectors, parsing |
| 9 Sep | Synthetic test dataset, centralized logging, ingestion and chunking pipelines |
| 12 Sep | Embeddings, retrieval-method comparison, Chroma store end to end |
| 13 Sep | Concurrency analysis (threads vs processes vs asyncio) |
| 15 Sep | Indexing with incremental, manifest-based index lifecycle and validation |
| 16 Sep | Query API, query understanding (rules first, LLM fallback), hybrid retrieval |
| 18–19 Sep | Cross-encoder rerank, context assembly, end-to-end test |
| 9 Nov | Documentation of architecture and learnings |

### Review checkpoint (Nov 2026)

Before going further, the project went through a structured **code review** and **design review**. Key findings:

1. **Document and chunk IDs changed on every ingestion run** (0 of 85 stable), which breaks incremental indexing and any evaluation labels.
2. **Provenance was lost on the dense path** (the vector store kept 4 fields, and fusion kept the dense copy), so citations were impossible.
3. **Query-understanding output was computed but unused**, and the reranker scored the original query.
4. **Evaluation was scheduled last (M14)**, so most decisions so far were unmeasured.
5. The corpus is too small to be interesting for retrieval experiments (85 docs → 88 chunks). **Its real difficulty is multi-hop rule reasoning and access control**, which points naturally towards tools and agents.

Strengths worth keeping: strict typing, 95 passing tests, contract-first design, deterministic tie-breaking, atomic persistence, and thorough ADRs.

### Phase 2: Re-plan into outcome slices (Nov 2026)

The remaining milestones M11–M25 were **replaced by six slices (S0–S5)**, each ending in something demonstrable and measured, plus a **deep-dive series** for design questions that deserve their own experiments.

Why slices instead of continuing in order:
- **Evaluation moves to the front** (S1), so generation, access control and agents are each measured as they arrive.
- **Correctness before features:** S0 fixes the data-integrity findings that every later slice depends on.
- **Vertical value:** each slice is usable on its own, which limits the cost of slipping.
- **Research is separated from delivery:** deep dives run alongside the slices without blocking them.

Where each original milestone went:

| Original | New home |
|---|---|
| M11 Generation, M12 Citations | E04 Grounded generation and citations (S2) |
| M13 Feedback | Deferred; covered in DD-15 |
| M14 Evaluation, M15 Failure analysis | E03 Evaluation foundation (S1), moved first; error analysis in every deep dive |
| M16 Optimization, M20 Performance and cost | Ledger and budgets (E06.S02), agent-vs-workflow cost table (E08.S02) |
| M17 Security and guardrails | E05 Access control (S3), E08.S03 safety evals |
| M18 Observability | E08.S01 Langfuse tracing |
| M19 Reliability | Guardian (E06.S02), provider fallback (E07.S01) |
| M21 Deployment and scaling | Deprioritised: docker-compose only; scale discussed in DD-15 |
| M22 Multi-tenancy and governance | E05 + DD-11 |
| M23 Production RAG | DD-15 |
| M24 Advanced RAG, M25 RAG + agents | E06 Agent core, E07 Providers and sandbox (S4) |

### Slices and exit criteria

| Slice | Outcome | Exit criteria |
|---|---|---|
| **S0** Shareable and correct | Repo safe to share; integrity findings fixed | Stable IDs test passes; dense results carry full metadata; CI green |
| **S1** Measured baseline | Golden set v1 + harness | Baseline report committed for dense / BM25 / hybrid / hybrid+rerank |
| **S2** Grounded answers | Cited answers that abstain | Citation accuracy and faithfulness scored; ≥90% abstention on out-of-scope |
| **S3** Access-aware | ACL pre-filter + rules engine tool | Zero leaks on access-restricted questions in CI |
| **S4** Agent core and evaluation | Agent loop, guardrails, memory, providers, sandbox | Agent vs workflow table (accuracy, cost per correct answer, p50/p95, steps); safety suite green |
| **S5** Demo and showcase | UI, diagrams, video | 5-minute walkthrough from README |

**Cut order if behind:** UI polish → second provider → Redis queue → bandit router (DD-19).
**Never cut:** the eval numbers, ACL, the agent loop, memory/state, the sandbox tool.

---

## 4. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Small corpus hides retrieval differences | Experiments inconclusive | Second, harder corpus chosen in DD-00; ZCompanyLLC stays the demo corpus |
| LLM-judge scores drift or are biased | Misleading quality numbers | Calibrate the judge against hand labels in DD-00/DD-10; report sample sizes |
| Model APIs or local model downloads unavailable | Experiments blocked | Provider-neutral `ModelClient`; notebooks runnable locally |
| Scope creep from deep dives | Slices slip | Deep dives are spikes with a fixed time box and never block a slice |
| Sandbox escape in `run_code` | Security | No network, resource limits, abuse tests, documented threat model |

---

## 5. Work breakdown

Generated from [`plan.yaml`](plan.yaml). Do not edit inside the markers; edit the YAML and run `plan.py render`.

<!-- BEGIN:BREAKDOWN (generated by plan.py render) -->

### Summary by milestone

| Milestone | Epics | Stories / spikes | Tasks | Done |
|---|---|---|---|---|
| **Phase 1: Retrieval pipeline (M0-M10)** (completed) | 1 | 9 | 0 | 10/10 |
| **S0: Shareable and correct** | 2 | 7 | 14 | 0/23 |
| **S1: Measured baseline** | 1 | 2 | 4 | 0/7 |
| **S2: Grounded answers** | 1 | 2 | 5 | 0/8 |
| **S3: Access-aware retrieval** | 1 | 2 | 5 | 0/8 |
| **S4: Agent core and evaluation** | 3 | 8 | 19 | 0/30 |
| **S5: Demo and showcase** | 1 | 2 | 4 | 0/7 |
| **Deep dives (ongoing)** | 1 | 20 | 0 | 0/21 |
| **Total** | | | | 10/114 |

### Milestones and epics

```mermaid
flowchart LR
  subgraph P1["Phase 1: Retrieval pipeline (M0-M10)"]
    E00["E00 Retrieval pipeline foundation (M0-M10)"]
  end
  subgraph S0["S0: Shareable and correct"]
    E01["E01 Repo hygiene and shareability"]
    E02["E02 Data integrity and provenance"]
  end
  P1 --> S0
  subgraph S1["S1: Measured baseline"]
    E03["E03 Evaluation foundation"]
  end
  S0 --> S1
  subgraph S2["S2: Grounded answers"]
    E04["E04 Grounded generation and citations"]
  end
  S1 --> S2
  subgraph S3["S3: Access-aware retrieval"]
    E05["E05 Access control and rules engine"]
  end
  S2 --> S3
  subgraph S4["S4: Agent core and evaluation"]
    E06["E06 Agent core"]
    E07["E07 Model providers and sandboxed code execution"]
    E08["E08 Agent evaluation and observability"]
  end
  S3 --> S4
  subgraph S5["S5: Demo and showcase"]
    E09["E09 Demo and showcase"]
  end
  S4 --> S5
  subgraph DD["Deep dives (ongoing)"]
    E10["E10 Deep-dive series: design decisions and trade-offs"]
  end
```

### Detailed breakdown

Legend: ✅ done · 🔵 in progress · ⬜ to do · ⛔ dropped

#### ✅ E00 · Retrieval pipeline foundation (M0-M10)
`Phase 1: Retrieval pipeline (M0-M10)` · `P0` · areas: ingestion, retrieval

**Goal.** Build an end-to-end retrieval pipeline over a fictional multi-country HR corpus (ZCompanyLLC: Sweden, Germany, India): ingest, parse, chunk, embed, index, query, understand, retrieve (hybrid), rerank and assemble context.  
**Why.** Learn and demonstrate enterprise RAG engineering contract-first, with strict typing, tests and an ADR for every major decision.  
**Links.** rag-platform/README.md (original M0-M25 table); rag-platform/docs/decisions/

- ✅ **E00.S01** M0: Engineering foundation (scaffold, domain models, identity) _(story · done 2026-09-06)_
  - Delivered: uv + Python/TS structure; Typed domain contracts and document identity model; ADRs M0.1-M0.6
- ✅ **E00.S02** M1-M2: Sources, connectors and parsing _(story · done 2026-09-06)_
  - Delivered: Source abstraction and registry; File connectors; PDF/DOCX/HTML/TXT parsing; ADRs M1, M2
- ✅ **E00.S03** M3: Chunking, test dataset and centralized logging _(story · done 2026-09-09)_
  - Delivered: Chunking strategies; Synthetic HR test dataset; JSON logging with request IDs; ADR M3, M3.1, M3.5
- ✅ **E00.S04** M4: Embeddings and vector store experiments _(story · done 2026-09-12)_
  - Delivered: Embedding abstraction with batching; Chroma store tested end-to-end; ADRs M4.1, M4.5
- ✅ **E00.S05** M5: Indexing and incremental index lifecycle _(story · done 2026-09-15)_
  - Delivered: Vector + inverted index; Manifest-based incremental indexing; Index validation scripts; ADRs M5.0, M5.1
- ✅ **E00.S06** M6-M7: Query API and query understanding _(story · done 2026-09-16)_
  - Delivered: FastAPI query endpoint; Rules-first query understanding with LLM fallback; ADR M6.0
- ✅ **E00.S07** M8-M9: Hybrid retrieval (BM25 + dense, RRF) and cross-encoder rerank _(story · done 2026-09-18)_
  - Delivered: BM25 + dense fused with RRF; Cross-encoder reranker; ADR M8.0
- ✅ **E00.S08** M10: Context assembly and E2E test _(story · done 2026-09-19)_
  - Delivered: Dedup, ordering, token budgeting; E2E run to context assembly; 95 tests passing, mypy --strict clean
- ✅ **E00.S09** Documentation pass and code + design review _(story · done 2026-11-25)_
  - Delivered: Architecture docs 0-10; Code review and design review written; Re-plan from M11-M25 to slices S0-S5

#### ⬜ E01 · Repo hygiene and shareability
`S0: Shareable and correct` · `P0` · areas: repo

**Goal.** Make the repository safe and pleasant for an outside reviewer to clone, read and run.  
**Why.** First impressions: third-party files in history, stale docs and missing CI undercut otherwise solid engineering.  

- ⬜ **E01.S01** Remove third-party content from the repo and its history _(story · M)_
  - _As the repo owner, I want no third-party copyrighted documents in the repo or its history, so that it is safe to share publicly._
  - Acceptance: No third-party PDFs under docs/ in HEAD; History rewritten (git filter-repo) and force-pushed; verified with git log --all -- <path>; README states the corpus is synthetic
  - ⬜ `E01.S01.T01` Inventory third-party files in docs/ and history _(XS)_
    - [ ] List PDFs and their origin
    - [ ] Decide keep/replace-with-link/delete for each
  - ⬜ `E01.S01.T02` Rewrite history with git filter-repo _(S)_
    - [ ] Back up the repo
    - [ ] Run filter-repo for the listed paths
    - [ ] Force-push and re-clone to verify
- ⬜ **E01.S02** Untrack generated artifacts _(story · S)_
  - _As a reviewer, I want only source in git, so that the repo is small and diffs are meaningful._
  - Acceptance: node_modules, logs, *.egg-info and sqlite files untracked; .gitignore covers them; Fresh clone still runs the tests
  - ⬜ `E01.S02.T01` Extend .gitignore and git rm --cached generated files _(XS)_
    - [ ] node_modules/
    - [ ] logs/
    - [ ] src/*.egg-info/
    - [ ] *.sqlite / chroma data
- ⬜ **E01.S03** Continuous integration _(story · S)_
  - _As a reviewer, I want a green CI badge, so that I can trust tests and types without running them._
  - Acceptance: GitHub Actions runs ruff, mypy --strict and pytest on push and PR for rag-platform/; Badge in README; Runs in under 5 minutes
  - ⬜ `E01.S03.T01` Add rag-platform CI workflow _(S)_
    - [ ] uv setup with cache
    - [ ] ruff + mypy --strict
    - [ ] pytest with coverage summary
    - [ ] Path filter on rag-platform/**
- ⬜ **E01.S04** Accurate README and planning docs _(story · S)_
  - _As a reviewer, I want the README to tell me what this is, its status and how to run it in five minutes._
  - Acceptance: Milestone table reflects reality and links PLANNING.md; Quickstart verified on a clean clone; Architecture diagram embedded; Links to ADRs, deep dives and the project board
  - ⬜ `E01.S04.T01` Rewrite rag-platform README _(S)_
    - [ ] What/why in 5 lines
    - [ ] Status table linked to PLANNING.md
    - [ ] Quickstart
    - [ ] Doc map
  - ⬜ `E01.S04.T02` Fix the template root README of the monorepo _(XS)_
    - [ ] One line per sub-project
    - [ ] Point to rag-platform as the flagship

#### ⬜ E02 · Data integrity and provenance
`S0: Shareable and correct` · `P0` · areas: ingestion, retrieval

**Goal.** Every chunk has a stable ID and full provenance on every retrieval path; query-understanding output is actually used.  
**Why.** Review findings C1-C3: IDs change on every ingestion run (0/85 stable), the dense path loses metadata so citations are impossible, and computed filters/rewrites are ignored.  
**Links.** Code review C1, C2, C3; Design review D4

- ⬜ **E02.S01** Stable document and chunk IDs across ingestion runs _(story · M)_
  - _As the indexing pipeline, I want deterministic IDs, so that incremental indexing and eval labels survive re-ingestion._
  - Acceptance: Re-ingesting an unchanged corpus yields 100% identical doc and chunk IDs (test); Changed document -> new version, same logical ID; ADR records the ID scheme and why UUIDv7 alone does not fix it
  - ⬜ `E02.S01.T01` Write failing stability test (ingest twice, compare IDs) _(XS)_
  - ⬜ `E02.S01.T02` Implement deterministic source ID / persisted source registry _(M)_
    - [ ] ID = hash(source_uri, logical path)
    - [ ] Chunk ID = hash(doc version, chunk ordinal, content hash)
    - [ ] Migration note for existing indexes
  - ⬜ `E02.S01.T03` ADR: identity scheme v2 _(XS)_
- ⬜ **E02.S02** Canonical chunk store with hydration _(story · L)_
  - _As the retrieval layer, I want indexes to return (id, score) and hydrate from one store, so that every result carries full metadata._
  - Acceptance: Postgres holds documents and chunks (system of record); Chroma/BM25 return IDs and scores only; Results from both paths carry identical metadata after RRF (test); docker-compose brings up Postgres
  - ⬜ `E02.S02.T01` Postgres schema and repository for documents and chunks _(M)_
    - [ ] Tables: documents, document_versions, chunks
    - [ ] Repository interface + tests (testcontainers or compose)
    - [ ] docker-compose service
  - ⬜ `E02.S02.T02` Hydration step after fusion _(S)_
    - [ ] Batch fetch by IDs
    - [ ] Preserve rank order
    - [ ] Test: dense-only hit has full metadata
  - ⬜ `E02.S02.T03` Sensitivity tags and owner metadata at ingestion _(S)_
    - [ ] Tiers: public / internal / personal / restricted
    - [ ] Tag rules per document type
    - [ ] Stored on chunk rows
- ⬜ **E02.S03** Use query-understanding output in retrieval and rerank _(story · S)_
  - _As a user, I want my query's detected country, intent and rewrite to shape retrieval, so that answers are more relevant._
  - Acceptance: Extracted filters applied as metadata pre-filters; Reranker scores against the rewritten query; Test per path; before/after numbers once S1 exists
  - ⬜ `E02.S03.T01` Wire filters and expansions into hybrid retrieval _(S)_
  - ⬜ `E02.S03.T02` Rerank with the rewritten query _(XS)_

#### ⬜ E03 · Evaluation foundation
`S1: Measured baseline` · `P0` · areas: eval

**Goal.** A versioned golden set and harness so every later decision is backed by numbers.  
**Why.** Design review headline: evaluation came last, so most decisions so far are unmeasured.  
**Links.** DD-00; Design review D1, D2

- ⬜ **E03.S01** Golden set v1 with span-based labels _(story · M)_
  - _As an engineer, I want ~40 labelled questions whose labels survive re-chunking, so that I can compare pipeline variants fairly._
  - Acceptance: ~40 questions tagged single-hop, multi-hop, structured, out-of-scope, access-restricted; Labels are (doc_path, quote) spans; Versioned file with schema validation; At least 5 per tag
  - ⬜ `E03.S01.T01` Label schema and loader _(S)_
    - [ ] Pydantic model
    - [ ] Span-to-chunk resolver
    - [ ] Tests
  - ⬜ `E03.S01.T02` Write and review the 40 questions _(M)_
    - [ ] Draft per tag
    - [ ] Check each quote resolves
    - [ ] Freeze as v1
- ⬜ **E03.S02** Retrieval eval harness and baseline _(story · M)_
  - _As an engineer, I want one command that scores retrieval, so that I get recall@k, MRR, nDCG, latency per variant._
  - Acceptance: CLI: eval retrieval --variant X writes a JSON + markdown report; Baseline numbers for dense, BM25, hybrid, hybrid+rerank committed; Per-tag breakdown
  - ⬜ `E03.S02.T01` Harness: metrics, runner, report _(M)_
  - ⬜ `E03.S02.T02` Run and commit baseline report _(S)_
- ⬜ **E03.S03** DD-00: Evaluation foundations _(spike · M)_
  - Acceptance: docs/deep-dives/DD-00-evaluation.md and notebook merged; Second (harder) corpus chosen; Decision log updated

#### ⬜ E04 · Grounded generation and citations
`S2: Grounded answers` · `P0` · areas: generation

**Goal.** Answers that cite their evidence and abstain when evidence is missing.  
**Why.** Original M11-M12; turns retrieval into a usable assistant and makes hallucination measurable.  

- ⬜ **E04.S01** Answer generation service _(story · M)_
  - _As an employee, I want a direct answer to my HR question, so that I don't read five policies._
  - Acceptance: POST /answer streams tokens (SSE); Prompt template versioned; Timeouts and one retry; Uses provider-neutral ModelClient
  - ⬜ `E04.S01.T01` ModelClient interface + first provider _(S)_
  - ⬜ `E04.S01.T02` Answer endpoint with streaming _(M)_
- ⬜ **E04.S02** Citations and abstention _(story · M)_
  - _As a user, I want every claim linked to a source, and an honest 'I don't know' when the corpus doesn't say._
  - Acceptance: Each answer sentence maps to >=1 chunk ID; Out-of-scope questions abstain >=90% on the golden set; Citation correctness and faithfulness scored
  - ⬜ `E04.S02.T01` Citation format and renderer _(S)_
  - ⬜ `E04.S02.T02` Abstention policy (score threshold + model instruction) _(S)_
  - ⬜ `E04.S02.T03` Answer eval: correctness, faithfulness, citation accuracy _(M)_

#### ⬜ E05 · Access control and rules engine
`S3: Access-aware retrieval` · `P0` · areas: security

**Goal.** Users only ever see what their role allows, and rule-based questions are answered deterministically.  
**Why.** The corpus's real challenge is access control and multi-hop rule reasoning (leave, notice periods, holidays per jurisdiction).  
**Links.** Design review D5; DD-11

- ⬜ **E05.S01** Principal-aware ACL pre-filter _(story · M)_
  - _As an employee, I must not see a colleague's PIP notes; as HR, I can._
  - Acceptance: Caller principal (employee / manager / HR) on every request; Filtering happens before ranking; Zero leaks on access-restricted golden questions (test in CI)
  - ⬜ `E05.S01.T01` Principal model and employee table _(S)_
  - ⬜ `E05.S01.T02` Pre-filter in both lexical and dense paths _(M)_
  - ⬜ `E05.S01.T03` ACL leak test suite _(S)_
- ⬜ **E05.S02** Jurisdiction rules engine as a tool _(story · M)_
  - _As a user asking 'how many leave days do I have left', I want an exact number, not an LLM guess._
  - Acceptance: Rules for SE, DE, IN leave and holidays encoded as data; Typed function with tests; Callable as a tool with JSON schema
  - ⬜ `E05.S02.T01` Encode rules and holiday calendars _(M)_
  - ⬜ `E05.S02.T02` Expose as tool with schema _(S)_

#### ⬜ E06 · Agent core
`S4: Agent core and evaluation` · `P0` · areas: agents

**Goal.** A controllable agent loop that plans, calls tools, remembers and stays within budget.  
**Why.** Moves the platform from retrieval to reasoning and decisions; measured against a fixed workflow on the same eval set.  
**Links.** DD-12; DD-13; DD-18

- ⬜ **E06.S01** Agent loop with tool registry and router _(story · L)_
  - _As a user with a multi-hop question, I want the system to plan and call the right tools._
  - Acceptance: Tool registry with typed schemas (read vs write effects); Router chooses workflow vs agent by query type; Tool errors returned as values, not exceptions
  - ⬜ `E06.S01.T01` Tool registry and schemas _(M)_
  - ⬜ `E06.S01.T02` Agent loop (plan, act, observe) _(M)_
  - ⬜ `E06.S01.T03` Router: workflow vs agent _(S)_
- ⬜ **E06.S02** Guardrails: Guardian, Ledger and HITL _(story · M)_
  - _As an operator, I want every run bounded in steps, cost and time, and write actions approved by a human._
  - Acceptance: Iteration cap, loop detection, token/cost budget enforced (tests); Ledger records tokens, cost, latency, cache hits per step; Write tools pause for approval
  - ⬜ `E06.S02.T01` Guardian (caps, loop detection, budgets) _(S)_
  - ⬜ `E06.S02.T02` Ledger per step _(S)_
  - ⬜ `E06.S02.T03` HITL approval gate for write tools _(S)_
- ⬜ **E06.S03** Conversation memory, run state and context packing _(story · L)_
  - _As a user, I want follow-up questions to work and long runs to survive restarts._
  - Acceptance: Validated, immutable message records; bounded history; Summarisation past a token budget; Run state persisted in Postgres; runs resumable; Context packer allocates budget across system, tools, evidence, history
  - ⬜ `E06.S03.T01` Conversation state component with edge-case tests _(M)_
    - [ ] Empty/invalid roles and content
    - [ ] Ordering and concurrency
    - [ ] Bounded size
    - [ ] Serialisation
  - ⬜ `E06.S03.T02` Persisted run state and resume _(M)_
  - ⬜ `E06.S03.T03` Context packer with budgets _(S)_

#### ⬜ E07 · Model providers and sandboxed code execution
`S4: Agent core and evaluation` · `P1` · areas: providers

**Goal.** Provider-neutral model access with tool calling and prompt caching, plus a safe code-execution tool.  
**Links.** DD-16; DD-17

- ⬜ **E07.S01** Two provider adapters with tool calling and prompt caching _(story · L)_
  - _As the platform, I want to swap or fall back between providers without touching agent code._
  - Acceptance: >=2 providers behind ModelClient; Tool calling and prompt caching implemented per provider; Fallback chain on errors/timeouts; Benchmark: tool-call reliability, latency, cost, cache savings
  - ⬜ `E07.S01.T01` Second provider adapter _(M)_
  - ⬜ `E07.S01.T02` Prompt caching + cache-hit metrics _(S)_
  - ⬜ `E07.S01.T03` Fallback chain and provider benchmark _(M)_
- ⬜ **E07.S02** Sandboxed run_code tool _(story · M)_
  - _As a user asking calendar arithmetic across countries, I want the agent to compute it in code, safely._
  - Acceptance: Code runs with no network and CPU/memory/time limits; Escape attempts in tests are blocked; Threat model documented (Node vm is not a boundary)
  - ⬜ `E07.S02.T01` Docker-based sandbox runner _(M)_
  - ⬜ `E07.S02.T02` Tool wrapper and abuse tests _(S)_

#### ⬜ E08 · Agent evaluation and observability
`S4: Agent core and evaluation` · `P0` · areas: eval, infra

**Goal.** Numbers that show when the agent beats the workflow, at what cost, and that it is safe.  
**Links.** DD-14; DD-15

- ⬜ **E08.S01** Tracing with Langfuse _(story · S)_
  - Acceptance: Self-hosted Langfuse in compose; Every run traced with steps, tool calls, tokens; Eval scores attached to traces
  - ⬜ `E08.S01.T01` Langfuse in compose and SDK instrumentation _(S)_
- ⬜ **E08.S02** Agent vs workflow comparison _(story · M)_
  - Acceptance: Table: accuracy, cost per correct answer, p50/p95 latency, steps, by query tag; Committed report with commit SHA
  - ⬜ `E08.S02.T01` Trajectory and task-success metrics _(M)_
  - ⬜ `E08.S02.T02` Run comparison and write up _(S)_
- ⬜ **E08.S03** Safety evaluation suite _(story · M)_
  - Acceptance: ACL-leak, prompt-injection-document and HITL-bypass cases; Runs in CI; results in report
  - ⬜ `E08.S03.T01` Plant prompt-injection documents in the corpus _(S)_
  - ⬜ `E08.S03.T02` Safety cases and CI job _(S)_

#### ⬜ E09 · Demo and showcase
`S5: Demo and showcase` · `P1` · areas: ui, docs

**Goal.** Anyone can understand and see the system working in five minutes.  

- ⬜ **E09.S01** TypeScript chat UI and streaming BFF _(story · M)_
  - Acceptance: SSE streaming answers with citations; Typed client generated from the FastAPI OpenAPI schema; Zod validation; Role switcher to demo ACL
  - ⬜ `E09.S01.T01` BFF with typed client _(S)_
  - ⬜ `E09.S01.T02` Chat UI with citations and role switcher _(M)_
- ⬜ **E09.S02** Architecture walkthrough and demo video _(story · M)_
  - Acceptance: Current-state architecture diagram; README walkthrough with eval numbers; 3-5 minute video
  - ⬜ `E09.S02.T01` Architecture diagrams (C4 context + container) _(S)_
  - ⬜ `E09.S02.T02` Record and link demo video _(S)_

#### ⬜ E10 · Deep-dive series: design decisions and trade-offs
`Deep dives (ongoing)` · `P2` · areas: docs

**Goal.** Each deep dive answers one design question with a doc, a runnable notebook and a decision-log entry.  
**Links.** Deep-dive plan and templates

- ⬜ **E10.S01** DD-01: Data cleaning and normalization _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S02** DD-02: Chunking strategies _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S03** DD-03: Embedding model selection _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S04** DD-04: Vector storage and index structures _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S05** DD-05: Lexical and hybrid retrieval, fusion _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S06** DD-06: Query understanding _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S07** DD-07: Reranking _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S08** DD-08: Context assembly _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S09** DD-09: Generation model selection _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S10** DD-10: Citations, faithfulness and hallucination _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S11** DD-11: Access control, PII and multi-tenancy _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S12** DD-12: From RAG to agents _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S13** DD-13: Agent reliability and controls _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S14** DD-14: Agent evaluation _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S15** DD-15: Observability, operations and scale _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S16** DD-16: LLM provider APIs in depth _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S17** DD-17: Code-generation agents and sandboxed execution _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S18** DD-18: Agent memory, state and context packing _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log
- ⬜ **E10.S19** DD-19: Adaptive model routing with bandits (stretch) _(spike · M)_
  - Acceptance: Deep-dive doc merged under docs/deep-dives/ following the template; Runnable notebook merged under notebooks/ and scored on the shared eval set; One-line entry added to the decision log

<!-- END:BREAKDOWN -->

---

## 6. Planning change log

| Date | Change | Reason |
|---|---|---|
| 2026-09-06 | Initial M0–M25 milestone plan | Follow the RAG pipeline end to end |
| 2026-11-25 | M11–M25 replaced by slices S0–S5 + deep-dive series; evaluation moved first | Code and design review (see §3) |
| 2026-12 | Plan moved to plan-as-code (`plan.yaml`) and GitHub Issues/Project | Traceability from epic to PR |
