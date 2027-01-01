import os
from collections.abc import Awaitable, Callable
from time import perf_counter
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.responses import Response

from rag_platform.context import ContextAssembler
from rag_platform.domain.models import GenerationConfig
from rag_platform.embeddings import SentenceTransformerEmbeddingModel
from rag_platform.generation.answer_generator import AnswerGenerator
from rag_platform.generation.prompt_builder import PromptBuilder
from rag_platform.generation.providers.openai_client import OpenAIModelClient
from rag_platform.logging import configure_logging
from rag_platform.orchestration.models import (
    QueryExecutionContext,
    QueryExecutionErrorCode,
    QueryExecutionStatus,
)
from rag_platform.orchestration.query_orchestrator import QueryOrchestrator
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter
from rag_platform.query import QueryService
from rag_platform.retrieval import (
    BM25IndexStore,
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    HybridRetriever,
    RRFFusion,
)
from rag_platform.vector_store import ChromaVectorStore

load_dotenv()

"""
The response contains
- Query
- Retrieval results
- Assembled context
- Context chunks and token count
- Latency

For M11, We'll extend it to include:
- Generated answer
- Provider and model information
- Existing retrieval/context diagnostics
"""


MODEL_NAME = "BAAI/bge-small-en-v1.5"
VECTOR_STORE_ROOT = "data/processed/vector_store/ZCompanyLLC"
SPARSE_INDEX_PATH = f"{VECTOR_STORE_ROOT}/bm25_index.json"
COLLECTION_NAME = "zcompany_hr_chunks"

DEFAULT_TOP_K = 5
MAX_TOP_K = 20


# -------------------------------------------------------------------
# Logging
# -------------------------------------------------------------------

logger = configure_logging(
    logger_name=__name__,
    log_file="logs/api.log",
)


# -------------------------------------------------------------------
# API models
# -------------------------------------------------------------------

class QueryRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(
        default=DEFAULT_TOP_K,
        ge=1,
        le=MAX_TOP_K,
    )


class QueryResult(BaseModel):
    chunk_id: str
    document_id: str
    text: str
    score: float
    rank: int
    metadata: dict[str, str]


class ContextChunkResponse(BaseModel):
    chunk_id: str
    document_id: str
    score: float
    rank: int
    token_count: int


class ContextResponse(BaseModel):
    text: str
    chunks: list[ContextChunkResponse]
    chunk_count: int
    token_count: int

class CitationSourceResponse(BaseModel):
    chunk_id: str
    document_id: str
    source_name: str | None = None
    source_uri: str | None = None
    page: int | None = None
    section: str | None = None

class QueryResponse(BaseModel):
    query: str
    answer: str
    provider: str
    model: str
    results: list[QueryResult]
    result_count: int
    context: ContextResponse
    latency_ms: float
    citations: list[CitationSourceResponse]

# -------------------------------------------------------------------
# Application services
# -------------------------------------------------------------------

def create_query_service() -> QueryService:
    embedding_model = SentenceTransformerEmbeddingModel(
        MODEL_NAME,
    )

    vector_store = ChromaVectorStore(
        path=VECTOR_STORE_ROOT,
        collection_name=COLLECTION_NAME,
        embedding_model=MODEL_NAME,
    )

    dense_retriever = DenseRetriever(
        embedding_model=embedding_model,
        vector_store=vector_store,
    )

    sparse_index = BM25IndexStore(SPARSE_INDEX_PATH)
    sparse_retriever = BM25Retriever(sparse_index)

    retriever = HybridRetriever(
        dense_retriever=dense_retriever,
        sparse_retriever=sparse_retriever,
        fusion=RRFFusion(),
    )

    reranker = CrossEncoderReranker()

    # M11: Generation configuration
    generation_config = GenerationConfig(
        model=os.getenv(
            "OPENAI_MODEL",
            "gpt-5.4-mini",
        ),
        temperature=0.0,
        max_output_tokens=1024,
    )

    prompt_builder = PromptBuilder()
    model_client = OpenAIModelClient()

    answer_generator = AnswerGenerator(
        prompt_builder=prompt_builder,
        model_client=model_client,
        config=generation_config,
    )

    return QueryService(
        retriever=retriever,
        reranker=reranker,
        context_assembler=ContextAssembler(),
        generator=answer_generator,
    )


query_service = create_query_service()

rag_adapter = RAGCapabilityAdapter(
    query_service=query_service,
)

query_orchestrator = QueryOrchestrator(
    rag_adapter=rag_adapter,
)


# -------------------------------------------------------------------
# FastAPI application
# -------------------------------------------------------------------

app = FastAPI(
    title="RAG Platform Query API",
    version="0.1.0",
)


# -------------------------------------------------------------------
# Request correlation and API observability
# -------------------------------------------------------------------

@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = (
        request.headers.get("X-Request-ID")
        or str(uuid4())
    )

    request.state.request_id = request_id

    start = perf_counter()

    logger.info(
        "request_started",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
        },
    )

    try:
        response = await call_next(request)

    except Exception:
        latency_ms = (perf_counter() - start) * 1000

        logger.exception(
            "request_failed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "latency_ms": round(latency_ms, 2),
            },
        )

        raise

    latency_ms = (perf_counter() - start) * 1000

    response.headers["X-Request-ID"] = request_id

    logger.info(
        "request_completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "latency_ms": round(latency_ms, 2),
        },
    )

    return response


# -------------------------------------------------------------------
# Health
# -------------------------------------------------------------------

@app.get("/health")
def health(request: Request) -> dict[str, str]:
    logger.info(
        "health_check",
        extra={
            "request_id": request.state.request_id,
        },
    )

    return {"status": "ok"}


# -------------------------------------------------------------------
# Query
# -------------------------------------------------------------------

@app.post("/query", response_model=QueryResponse)
def query(
    request: Request,
    payload: QueryRequest,
) -> QueryResponse:

    request_id = request.state.request_id

    execution_context = QueryExecutionContext(
        request_id=request_id,
        execution_id=str(uuid4()),
        tenant_id=None,
        principal_id=None,
    )

    logger.info(
        "query_started",
        extra={
            "request_id": request_id,
            "execution_id": execution_context.execution_id,
            "top_k": payload.top_k,
            "query_length": len(payload.query),
        },
    )

    start = perf_counter()

    outcome = query_orchestrator.execute(
        context=execution_context,
        query=payload.query,
        top_k=payload.top_k,
    )

    if outcome.status is QueryExecutionStatus.FAILED:
        latency_ms = (perf_counter() - start) * 1000

        error_code = outcome.error_code

        # logger.warning(
        #     "query_execution_failed",
        #     extra={
        #         "request_id": request_id,
        #         "execution_id": execution_context.execution_id,
        #         "error_code": (
        #             error_code.value if error_code else None
        #         ),
        #         "latency_ms": round(latency_ms, 2),
        #     },
        # )

        logger.error(
            "query_execution_failed",
            extra={
                "request_id": request_id,
                "execution_id": execution_context.execution_id,
                "error_code": outcome.error_code.value if outcome.error_code else None,
                "diagnostics": dict(outcome.diagnostics),
            },
        )

        if error_code is QueryExecutionErrorCode.CITATION_GROUNDING:
            raise HTTPException(
                status_code=502,
                detail="Generated answer failed citation validation.",
            )

        if error_code is QueryExecutionErrorCode.GENERATION:
            raise HTTPException(
                status_code=502,
                detail="Answer generation failed.",
            )

        if error_code is QueryExecutionErrorCode.INVALID_QUERY:
            raise HTTPException(
                status_code=400,
                detail=outcome.error,
            )

        raise HTTPException(
            status_code=503,
            detail="Query service unavailable.",
        )

    if outcome.result is None:
        # Defensive guard: a successful outcome must contain a result.
        logger.error(
            "query_execution_missing_result",
            extra={
                "request_id": request_id,
                "execution_id": execution_context.execution_id,
            },
        )
        raise HTTPException(
            status_code=503,
            detail="Query service unavailable.",
        )

    rag_result = outcome.result

    results = rag_result.retrieval_results
    context_package = rag_result.context_package
    generation_result = rag_result.generation_result
    citation_sources = rag_result.citation_sources

    latency_ms = (perf_counter() - start) * 1000

    logger.info(
        "query_completed",
        extra={
            "request_id": request_id,
            "execution_id": execution_context.execution_id,
            "top_k": payload.top_k,
            "result_count": len(results),
            "context_chunk_count": len(context_package.chunks),
            "context_token_count": context_package.token_count,
            "provider": generation_result.provider,
            "model": generation_result.model,
            "prompt_tokens": generation_result.prompt_tokens,
            "completion_tokens": generation_result.completion_tokens,
            "finish_reason": generation_result.finish_reason,
            "latency_ms": round(latency_ms, 2),
            "citation_count": len(citation_sources),
        },
    )

    return QueryResponse(
        query=payload.query,
        answer=generation_result.answer,
        provider=generation_result.provider,
        model=generation_result.model,
        results=[
            QueryResult(
                chunk_id=str(result.chunk.chunk_id),
                document_id=str(result.chunk.document_id),
                text=result.chunk.text,
                score=result.score,
                rank=result.rank,
                metadata=dict(result.chunk.metadata),
            )
            for result in results
        ],
        result_count=len(results),
        context=ContextResponse(
            text=context_package.context_text,
            chunks=[
                ContextChunkResponse(
                    chunk_id=str(context_chunk.chunk.chunk_id),
                    document_id=str(context_chunk.chunk.document_id),
                    score=context_chunk.score,
                    rank=context_chunk.rank,
                    token_count=context_chunk.token_count,
                )
                for context_chunk in context_package.chunks
            ],
            chunk_count=len(context_package.chunks),
            token_count=context_package.token_count,
        ),
        latency_ms=round(latency_ms, 2),
        citations=[
            CitationSourceResponse(
                chunk_id=source.chunk_id,
                document_id=source.document_id,
                source_name=source.source_name,
                source_uri=source.source_uri,
                page=source.page,
                section=source.section,
            )
            for source in citation_sources
        ],
    )
