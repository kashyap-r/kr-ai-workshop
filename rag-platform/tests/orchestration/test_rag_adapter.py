from typing import cast
from unittest.mock import Mock, create_autospec

import pytest

from rag_platform.citations.models import CitationValidationResult
from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
    RetrievalResult,
)
from rag_platform.generation.errors import GenerationError
from rag_platform.orchestration.exceptions import QueryCapabilityError
from rag_platform.orchestration.models import (
    QueryCapability,
    QueryExecutionContext,
    QueryExecutionErrorCode,
    QueryExecutionPlan,
    RAGCapabilityResult,
)
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter
from rag_platform.query.service import (
    CitationGroundingError,
    QueryService,
)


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

def test_adapter_does_not_translate_unexpected_exception(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    original_exception = RuntimeError("Unexpected failure")

    query_service.query_with_generation.side_effect = original_exception

    with pytest.raises(RuntimeError) as exc_info:
        adapter.execute(execution_context, execution_plan)

    assert exc_info.value is original_exception

"""CitationGroundingError translation"""
def test_execute_translates_citation_grounding_error(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    validation = CitationValidationResult(
        is_valid=False,
        cited_chunk_ids=(),
        unknown_chunk_ids=("unknown-chunk",),
        malformed_markers=(),
        errors=("Unknown citation reference",),
    )

    original_exception = CitationGroundingError(validation)

    query_service.query_with_generation.side_effect = original_exception

    with pytest.raises(QueryCapabilityError) as exc_info:
        adapter.execute(execution_context, execution_plan)

    assert (
        exc_info.value.error_code
        == QueryExecutionErrorCode.CITATION_GROUNDING
    )
    assert str(exc_info.value) == str(original_exception)
    assert exc_info.value.__cause__ is original_exception

"""GenerationError translation"""
def test_execute_translates_generation_error(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    original_exception = GenerationError(
        "LLM provider failed"
    )

    query_service.query_with_generation.side_effect = original_exception

    with pytest.raises(QueryCapabilityError) as exc_info:
        adapter.execute(execution_context, execution_plan)

    assert (
        exc_info.value.error_code
        == QueryExecutionErrorCode.GENERATION
    )
    assert str(exc_info.value) == str(original_exception)
    assert exc_info.value.__cause__ is original_exception

"""ValueError translation"""
def test_execute_translates_value_error(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    original_exception = ValueError(
        "top_k must be positive"
    )

    query_service.query_with_generation.side_effect = original_exception

    with pytest.raises(QueryCapabilityError) as exc_info:
        adapter.execute(execution_context, execution_plan)

    assert (
        exc_info.value.error_code
        == QueryExecutionErrorCode.INVALID_QUERY
    )
    assert str(exc_info.value) == str(original_exception)
    assert exc_info.value.__cause__ is original_exception


def test_citation_grounding_error_preserves_validation_diagnostics(
    adapter: RAGCapabilityAdapter,
    query_service: Mock,
    execution_context: QueryExecutionContext,
    execution_plan: QueryExecutionPlan,
) -> None:
    validation = CitationValidationResult(
        is_valid=False,
        cited_chunk_ids=(),
        unknown_chunk_ids=("unknown-chunk-1",),
        malformed_markers=("[bad-marker]",),
        errors=("Unknown citation", "Malformed citation"),
    )
    query_service.query_with_generation.side_effect = (
        CitationGroundingError(validation)
    )

    with pytest.raises(QueryCapabilityError) as exc_info:
        adapter.execute(execution_context, execution_plan)

    assert exc_info.value.error_code == QueryExecutionErrorCode.CITATION_GROUNDING
    assert exc_info.value.diagnostics == {
        "error_count": 2,
        "unknown_citation_count": 1,
        "malformed_marker_count": 1,
    }
