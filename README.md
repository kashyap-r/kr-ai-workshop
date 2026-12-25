# kr-ai-workshop

Code for my AI engineering projects and prototypes. Design docs, decisions and notes live in **[kr-tech-docs](https://github.com/kashyap-r/kr-tech-docs)**.

## Projects

| Project | What it does | Status | Docs |
|---|---|---|---|
| **[rag-platform](rag-platform)** | RAG pipeline built without a framework: ingestion, chunking, hybrid search, reranking, context assembly | Answer generation in progress | [Architecture and decisions](https://github.com/kashyap-r/kr-tech-docs/tree/main/projects/rag-platform) |
| **[multi-provider-llm-client](multi-provider-llm-client)** | One interface for Ollama, Gemini and Groq, with retries, metrics and structured logs | Core built, tests being updated | [README](multi-provider-llm-client/README.md) |
| **[code-review-agent](code-review-agent)** | Collects the changes between two Git revisions, as the base for a review agent | First milestone | [Start here](code-review-agent/START-HERE.md) |

**Practice code:** [typescript](typescript), [ts-agent-runtime](ts-agent-runtime), [python](python) and [ai-Xplorer](ai-Xplorer).

## RAG Platform

![RAG Platform architecture](https://raw.githubusercontent.com/kashyap-r/kr-tech-docs/main/diagrams/rag-platform.png)

You need Python 3.14 and [uv](https://docs.astral.sh/uv/). The sample data is a fictional HR corpus, included in the repo.

```bash
git clone https://github.com/kashyap-r/kr-ai-workshop.git
cd kr-ai-workshop/rag-platform
uv sync

uv run python scripts/1.ingest_documents.py
uv run python scripts/2.0.chunk_documents.py
uv run python scripts/5.0.index_documents.py
uv run uvicorn rag_platform.api:app --reload
```

Then ask a question from a second terminal:

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How many days can an employee in India work remotely each week?", "top_k": 5}'
```

The API returns the best-matching passages and the assembled context. It doesn't write an answer yet.

## Multi-Provider LLM Client

![LLM client architecture](https://raw.githubusercontent.com/kashyap-r/kr-tech-docs/main/diagrams/multi-provider-llm-client.png)

```bash
cd kr-ai-workshop/multi-provider-llm-client
pip install -e .
cp .env-example .env    # choose a provider and fill in the settings
python examples/ask.py
```

## About this repository

These are independent learning projects. They aren't affiliated with, or derived from, the code, data or intellectual property of any past or present employer. Third-party libraries belong to their authors.

Released under the [MIT License](LICENSE).
