from typing import cast
from unittest.mock import Mock, create_autospec

import pytest

from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
    RetrievalResult,
)
from rag_platform.orchestration.models import (
    QueryCapability,
    QueryExecutionContext,
    QueryExecutionPlan,
    RAGCapabilityResult,
)
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter
from rag_platform.query.service import QueryService


@pytest.fixture
def query_service() -> Mock:
    return cast(
        Mock,
        create_autospec(QueryService, instance=True),
    )

@pytest.fixture
def adapter(query_service: Mock) -> RAGCapabilityAdapter:
    return RAGCapabilityAdapter(cast(QueryService, query_service))

@pytest.fixture
def execution_context() -> QueryExecutionContext:
    return QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )

@pytest.fixture
def execution_plan() -> QueryExecutionPlan:
    return QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="What is the leave policy?",
        top_k=5,
    )

@pytest.fixture
def rag_result_data() -> tuple[
    tuple[RetrievalResult, ...],
    ContextPackage,
    GenerationResult,
    tuple[CitationSource, ...],
]:
    retrieval_results: tuple[RetrievalResult, ...] = ()
    context_package = ContextPackage(
        query="What is the leave policy?",
        chunks=(),
        context_text="Employee leave policy context",
        token_count=10,
    )
    generation_result = GenerationResult(
        answer="Employees are entitled to leave.",
        provider="openai",
        model="gpt-4o-mini",
    )
    citation_sources = (
        CitationSource(
            chunk_id="chunk-001",
            document_id="doc-001",
            source_name="employee-handbook.md",
        ),
    )

    return (
        retrieval_results,
        context_package,
        generation_result,
        citation_sources,
    )

def test_execute_invokes_query_service(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
    rag_result_data: tuple[
        tuple[RetrievalResult, ...],
        ContextPackage,
        GenerationResult,
        tuple[CitationSource, ...],
    ],
) -> None:
    query_service.query_with_generation.return_value = rag_result_data

    adapter.execute(execution_context, execution_plan)

    query_service.query_with_generation.assert_called_once_with(
        query="What is the leave policy?",
        top_k=5,
    )

def test_execute_maps_query_service_result(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
    rag_result_data: tuple[
        tuple[RetrievalResult, ...],
        ContextPackage,
        GenerationResult,
        tuple[CitationSource, ...],
    ],
) -> None:
    query_service.query_with_generation.return_value = rag_result_data

    result = adapter.execute(execution_context, execution_plan)

    assert isinstance(result, RAGCapabilityResult)
    assert result.retrieval_results is rag_result_data[0]
    assert result.context_package is rag_result_data[1]
    assert result.generation_result is rag_result_data[2]
    assert result.citation_sources is rag_result_data[3]


def test_execute_uses_plan_arguments(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    rag_result_data: tuple[
        tuple[RetrievalResult, ...],
        ContextPackage,
        GenerationResult,
        tuple[CitationSource, ...],
    ],
) -> None:

    plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="How does parental leave work?",
        top_k=10,
    )
    query_service.query_with_generation.return_value = rag_result_data

    adapter.execute(execution_context, plan)

    query_service.query_with_generation.assert_called_once_with(
        query="How does parental leave work?",
        top_k=10,
    )


def test_execute_propagates_query_service_exception(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    query_service.query_with_generation.side_effect = RuntimeError(
        "RAG pipeline failed"
    )

    with pytest.raises(RuntimeError, match="RAG pipeline failed"):
        adapter.execute(execution_context, execution_plan)
