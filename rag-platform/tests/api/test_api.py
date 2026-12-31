import logging
from typing import cast

from fastapi.testclient import TestClient

import rag_platform.api as api
from rag_platform.api import app
from rag_platform.citations.models import CitationValidationResult
from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextChunk,
    ContextPackage,
    DocumentChunk,
    GenerationResult,
    RetrievalResult,
)
from rag_platform.domain.types import ChunkID, DocumentID
from rag_platform.generation.errors import GenerationError
from rag_platform.orchestration.query_orchestrator import QueryOrchestrator
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter
from rag_platform.query.service import CitationGroundingError, QueryService


class LogCaptureHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)

def make_result(
    chunk_id: str = "chunk-1",
    document_id: str = "doc-1",
) -> RetrievalResult:
    chunk = DocumentChunk(
        chunk_id=ChunkID(chunk_id),
        document_id=DocumentID(document_id),
        document_version=1,
        chunking_version="v1",
        text="Employees may work remotely two days per week.",
        metadata={"source": "test"},
        sequence_number=0,
        start_offset=0,
        end_offset=46,
    )

    return RetrievalResult(
        chunk=chunk,
        score=0.95,
        rank=1,
    )


class FakeQueryService:
    citation_sources: tuple[CitationSource, ...] = ()

    def __init__(self) -> None:
        self.citation_sources: tuple[CitationSource, ...] = ()
        self.raise_citation_error = False
        self.failure: Exception | None = None

    def query(
        self,
        query: str,
        *,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        if query == "work from home":
            return []

        return [make_result()]

    def query_with_context(
        self,
        query: str,
        *,
        top_k: int = 5,
    ) -> tuple[list[RetrievalResult], ContextPackage]:
        results = self.query(
            query,
            top_k=top_k,
        )

        if not results:
            return (
                results,
                ContextPackage(
                    query=query,
                    chunks=(),
                    context_text="",
                    token_count=0,
                ),
            )

        result = results[0]

        context_chunk = ContextChunk(
            chunk=result.chunk,
            score=result.score,
            rank=result.rank,
            token_count=12,
        )

        context_package = ContextPackage(
            query=query,
            chunks=(context_chunk,),
            context_text=(
                "[Context 1]\n"
                "Document ID: doc-1\n"
                "Chunk ID: chunk-1\n"
                "Content:\n"
                "Employees may work remotely two days per week."
            ),
            token_count=12,
        )

        return results, context_package

    def query_with_generation(
        self,
        query: str,
        top_k: int = 5,
    ) -> tuple[
        list[RetrievalResult],
        ContextPackage,
        GenerationResult,
        tuple[CitationSource, ...],
    ]:
        if self.failure is not None:
            raise self.failure

        results, context_package = self.query_with_context(
            query=query,
            top_k=top_k,
        )

        generation_result = GenerationResult(
            answer="This is a generated test answer.",
            provider="fake",
            model="fake-model",
        )

        if self.raise_citation_error:
            raise CitationGroundingError(
                CitationValidationResult(
                    is_valid=False,
                    cited_chunk_ids=("chunk-1",),
                    unknown_chunk_ids=("unknown-chunk",),
                    malformed_markers=(),
                    errors=("Unknown citation chunk ID.",),
                )
            )

        return (
                results,
                context_package,
                generation_result,
                self.citation_sources,
            )


fake_query_service = FakeQueryService()

api.query_service = cast(
    QueryService,
    fake_query_service,
)

api.rag_adapter = RAGCapabilityAdapter(
    query_service=cast(QueryService, fake_query_service),
)

api.query_orchestrator = QueryOrchestrator(
    rag_adapter=api.rag_adapter,
)

client = TestClient(app)

def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_query() -> None:
    response = client.post(
        "/query",
        json={
            "query": "work from home",
            "top_k": 5,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["query"] == "work from home"
    assert body["results"] == []
    assert body["result_count"] == 0

    assert body["context"]["text"] == ""
    assert body["context"]["chunks"] == []
    assert body["context"]["chunk_count"] == 0
    assert body["context"]["token_count"] == 0

    assert "latency_ms" in body


def test_query_rejects_empty_query() -> None:
    response = client.post(
        "/query",
        json={
            "query": "",
            "top_k": 5,
        },
    )

    assert response.status_code == 422


def test_query_rejects_invalid_top_k() -> None:
    response = client.post(
        "/query",
        json={
            "query": "work from home",
            "top_k": 0,
        },
    )

    assert response.status_code == 422


def test_query_api_returns_context() -> None:
    response = client.post(
        "/query",
        json={
            "query": "What is the remote work policy?",
            "top_k": 1,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["query"] == "What is the remote work policy?"
    assert body["result_count"] == 1

    assert len(body["results"]) == 1

    result = body["results"][0]

    assert result["chunk_id"] == "chunk-1"
    assert result["document_id"] == "doc-1"
    assert result["rank"] == 1
    assert result["score"] == 0.95

    assert "context" in body

    context = body["context"]

    assert context["chunk_count"] == 1
    assert context["token_count"] == 12

    assert context["text"].startswith("[Context 1]")

    assert len(context["chunks"]) == 1

    context_chunk = context["chunks"][0]

    assert context_chunk["chunk_id"] == "chunk-1"
    assert context_chunk["document_id"] == "doc-1"
    assert context_chunk["rank"] == 1
    assert context_chunk["score"] == 0.95
    assert context_chunk["token_count"] == 12

def test_query_api_returns_resolved_citations() -> None:
    fake_service = api.query_service

    assert isinstance(fake_service, FakeQueryService)

    fake_service.citation_sources = (
        CitationSource(
            chunk_id="chunk-1",
            document_id="doc-1",
            source_name="employee-handbook.md",
            source_uri="https://example.com/employee-handbook",
            page=12,
            section="Remote Work Policy",
        ),
    )

    response = client.post(
        "/query",
        json={
            "query": "What is the remote work policy?",
            "top_k": 1,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["citations"] == [
        {
            "chunk_id": "chunk-1",
            "document_id": "doc-1",
            "source_name": "employee-handbook.md",
            "source_uri": "https://example.com/employee-handbook",
            "page": 12,
            "section": "Remote Work Policy",
        }
    ]

    fake_service.citation_sources = ()

def test_query_api_returns_502_for_citation_grounding_failure() -> None:
    fake_service = api.query_service
    assert isinstance(fake_service, FakeQueryService)

    fake_service.raise_citation_error = True

    response = client.post(
        "/query",
        json={
            "query": "What is the remote work policy?",
            "top_k": 1,
        },
    )

    fake_service.raise_citation_error = False

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Generated answer failed citation validation."
    }

def test_query_preserves_request_id() -> None:
    request_id = "test-request-123"

    response = client.post(
        "/query",
        headers={"X-Request-ID": request_id},
        json={
            "query": "What is the remote work policy?",
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id

"""Generation failure returns HTTP 502"""
def test_query_api_returns_502_for_generation_failure() -> None:
    fake_service = api.query_service
    assert isinstance(fake_service, FakeQueryService)

    fake_service.failure = GenerationError("LLM provider unavailable")

    try:
        response = client.post(
            "/query",
            json={
                "query": "What is the remote work policy?",
                "top_k": 1,
            },
        )
    finally:
        fake_service.failure = None

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Answer generation failed."
    }

"""Invalid query returns HTTP 400"""
def test_query_api_returns_400_for_invalid_query() -> None:
    fake_service = api.query_service
    assert isinstance(fake_service, FakeQueryService)

    fake_service.failure = ValueError("Invalid query input")

    try:
        response = client.post(
            "/query",
            json={
                "query": "What is the remote work policy?",
                "top_k": 1,
            },
        )
    finally:
        fake_service.failure = None

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid query input"
    }

"""Unexpected failure returns HTTP 503"""
def test_query_api_returns_503_for_unexpected_failure() -> None:
    fake_service = api.query_service
    assert isinstance(fake_service, FakeQueryService)

    fake_service.failure = RuntimeError("Unexpected RAG failure")

    try:
        response = client.post(
            "/query",
            json={
                "query": "What is the remote work policy?",
                "top_k": 1,
            },
        )
    finally:
        fake_service.failure = None

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Query service unavailable."
    }

"""Test A - Citation diagnostics are logged but not exposed"""
def test_query_logs_citation_diagnostics_without_exposing_them() -> None:
    fake_service = api.query_service
    assert isinstance(fake_service, FakeQueryService)

    request_id = "diagnostics-request-001"

    validation = CitationValidationResult(
        is_valid=False,
        cited_chunk_ids=("chunk-1",),
        unknown_chunk_ids=("unknown-chunk-1",),
        malformed_markers=("[bad-marker]",),
        errors=(
            "Unknown citation",
            "Malformed citation",
        ),
    )

    handler = LogCaptureHandler()
    api.logger.addHandler(handler)

    fake_service.failure = CitationGroundingError(validation)

    try:
        response = client.post(
            "/query",
            headers={"X-Request-ID": request_id},
            json={
                "query": "What is the remote work policy?",
                "top_k": 1,
            },
        )
    finally:
        fake_service.failure = None
        api.logger.removeHandler(handler)

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Generated answer failed citation validation."
    }

    assert "diagnostics" not in response.json()
    assert "error_count" not in response.json()

    failure_records = [
        record
        for record in handler.records
        if record.getMessage() == "query_execution_failed"
    ]

    assert len(failure_records) == 1

    record = failure_records[0]

    assert getattr(record, "request_id", None) == request_id
    assert getattr(record, "execution_id", None)
    assert getattr(record, "error_code", None) == "citation_grounding"

    assert getattr(record, "diagnostics", None) == {
        "error_count": 2,
        "unknown_citation_count": 1,
        "malformed_marker_count": 1,
    }

"""Test B — Successful execution logs correlation IDs"""

def test_query_completed_log_contains_correlation_ids() -> None:
    request_id = "success-request-001"

    handler = LogCaptureHandler()
    api.logger.addHandler(handler)

    try:
        response = client.post(
            "/query",
            headers={"X-Request-ID": request_id},
            json={
                "query": "What is the remote work policy?",
                "top_k": 1,
            },
        )
    finally:
        api.logger.removeHandler(handler)

    assert response.status_code == 200

    completion_records = [
        record
        for record in handler.records
        if record.getMessage() == "query_completed"
    ]

    assert len(completion_records) == 1

    record = completion_records[0]

    assert getattr(record, "request_id", None) == request_id
    assert getattr(record, "execution_id", None)
