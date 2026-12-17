## Intent Detection and Routing Engine

### 1. Introduction

The idea is to not build a sophistcated "AI Router", but build a small but architecturally serious Intent Detection and Routing Engine that demonstrates the decision making process and leaves clear expetension points.

Intent detection is not "decide whether to use RAG or Agent". It is a decision system that determines the user's goal, required capabilities, data sources, execution complexity and therefort the appropriate execution path.

Importantly, the router itself does not need to be an agent. It is better modeled initially as a deterministic/ hybrid routing workflow.

A high-level flow diagram

User Request
     │
     ▼
┌─────────────────────────┐
│ Intent Analysis &       │
│ Routing                 │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ Orchestration &         │
│ Planning                │
└────────────┬────────────┘
             │
       ┌─────┴─────┬──────────┬───────────┐
       ▼           ▼          ▼           ▼
    SQL/Data    Search       RAG       GenAI/Agent

### 2. What question does Intent Detection answer?

The subtle but extremely important distinction is:

Intent Detection answers:
     "What is the user trying to accomplish?"

Routing answers:
     "What capability / path should handle it?"

Orchestration answers:
     "What steps need to be executed?

Agent answers:
     "Can the system dynamically decide and execute those steps?"

So, what we're trying to build..?

                      ┌─────────────────────┐
                      │    User Query       │
                      └──────────┬──────────┘
                                 │
                                 ▼
                     ┌──────────────────────┐
                     │ Query Understanding  │
                     └──────────┬───────────┘
                                │
             ┌──────────────────┼──────────────────┐
             │                  │                  │
             ▼                  ▼                  ▼
          Intent             Entities          Attributes
             │                  │                  │
             │              "PTO"              freshness
             │              "John"             sensitivity
             │              "2026"              ambiguity
             ▼
       Required Capability
             │
             ▼
       Execution Strategy
             │
       ┌─────┼─────┬────────┬────────┐
       ▼     ▼     ▼        ▼        ▼
      SQL  Search  RAG     GenAI    Agent

### 3. What exactly are we trying to classify?

| User request | Intent | Capability | Path |
|---|---|---|---|
| "What is the PTO policy?" | INFORMATION | Knowledge retrieval | RAG |
| "Find the onboarding policy document" | SEARCH | Document search | Search |
| "What is my PTO balance?" | DATA_QUERY | Structured data | SQL/API |
| "Show employees in engineering" | DATA_QUERY | Structured data | SQL/API |
| "Explain our parental leave policy" | INFORMATION | Knowledge + synthesis | RAG |
| "Write an email announcing the new policy" | GENERATION | Content generation | LLM |
| "Summarize this document" | SUMMARIZATION | Transformation | LLM |
| "Book a meeting with my manager" | ACTION | External tool | Workflow |
| "Book travel and create an expense report" | MULTI_STEP_ACTION | Multiple tools | Agent |
| "What does this document say about relocation?" | INFORMATION | Document grounding | RAG |
| "Search for documents mentioning relocation" | SEARCH | Search engine | Keyword/Hybrid Search |
| "Compare our PTO policy with the old policy" | COMPARISON | Multi-document retrieval | RAG |
| "I need to onboard a new employee: create account, assign training and schedule orientation" | WORKFLOW | Multiple actions | Agent/Workflow |


### 4. So, what dimensions should the Query Analyzer extract?

We define a QueryAnalysis object. 

class QueryAnalysis:
    intent: str
    domain: str
    entities: list
    required_capability: str

    needs_retrieval: bool
    needs_generation: bool
    needs_action: bool
    needs_structured_data: bool

    multi_step: bool
    ambiguity: float
    sensitivity: str
    freshness_requirement: str

    confidence: float
    reasoning: str
    route: str

For example:

Query
"Explain the company's parental leave policy for new employees."

Analyzer:
{
  "intent": "information_retrieval",
  "domain": "HR_POLICY",
  "entities": [
    "parental leave",
    "new employees"
  ],
  "required_capability": "knowledge_retrieval",

  "needs_retrieval": true,
  "needs_generation": true,
  "needs_action": false,
  "needs_structured_data": false,

  "multi_step": false,
  "ambiguity": 0.05,
  "sensitivity": "normal",
  "freshness_requirement": "current",

  "confidence": 0.96,
  "route": "RAG"
}

This becomes the contract between your router and downstream systems.

### 5. The actual decision tree
This is what I would implement first.

                       User Query
                           │
                           ▼
                 ┌───────────────────┐
                 │ Basic Query        │
                 │ Normalization      │
                 └─────────┬─────────┘
                           │
                           ▼
                 ┌───────────────────┐
                 │ Query Analysis    │
                 └─────────┬─────────┘
                           │
              ┌────────────┼─────────────┐
              │            │             │
              ▼            ▼             ▼
          ACTION?       DATA?         KNOWLEDGE?
              │            │             │
             YES          YES           YES
              │            │             │
              ▼            ▼             ▼
        Multi-step?    Structured?    Search needed?
          │     │       │     │         │      │
         YES    NO     YES    NO       YES    NO
          │      │      │      │        │      │
          ▼      ▼      ▼      ▼        ▼      ▼
        AGENT  WORKFLOW  SQL  LLM      RAG   LLM

We'd add another branch:
             SEARCH INTENT?
                  │
                 YES
                  │
          ┌───────┴────────┐
          ▼                ▼
    Exact/lexical       Semantic
          │                │
       Keyword       Vector/Hybrid

### 6. Keyword Search vs RAG
This is one of the questions you specifically asked.

The distinction should not simply be:
"Does the query contain keywords?"

Instead:
Keyword / Search
The user wants to find things.

Examples:
     "Find documents about parental leave."

     "Search onboarding policy."

     "Show me all documents mentioning relocation."

The expected output is primarily:
     documents
     results
     snippets
     metadata
     links

RAG
The user wants the system to answer something using organizational knowledge.

Example:
"What is our parental leave policy?"

The expected output is:

     synthesized answer
     +
     supporting evidence
     +
     citations

So:
     "Find documents about X"
               ↓
          SEARCH

     "What does our policy say about X?"
               ↓
          RAG

There can obviously be hybrid cases.

### 7. When does SQL/Data Query enter?
This is another critical distinction.

Consider:
     "What is my PTO balance?"

That's not RAG.

You don't want:
     PTO balance
     ↓
     vector database
     ↓
     retrieve something
     ↓
     LLM guesses

You want:

     User
     ↓
     Intent Analyzer
     ↓
     DATA_QUERY
     ↓
     Employee/Workday API
     ↓
     Actual PTO balance

Likewise:
     "How many employees joined last month?"

That's structured data.

So our router needs to detect:

Is the answer contained in:
    │
    ├── structured enterprise data?
    ├── unstructured knowledge?
    ├── both?
    └── external system?

This is much more important architecturally than merely detecting "RAG."

### 8. And then Agent vs Workflow
This is where many GenAI architectures become unnecessarily complicated.

Suppose:
"Create a new employee onboarding request."

Maybe the process is fixed:

