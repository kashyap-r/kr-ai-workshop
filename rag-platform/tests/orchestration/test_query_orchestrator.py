from typing import cast
from unittest.mock import Mock, create_autospec

import pytest

from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
)
from rag_platform.orchestration.exceptions import QueryCapabilityError
from rag_platform.orchestration.models import (
    QueryCapability,
    QueryExecutionContext,
    QueryExecutionErrorCode,
    QueryExecutionOutcome,
    QueryExecutionPlan,
    QueryExecutionStatus,
    RAGCapabilityResult,
)
from rag_platform.orchestration.query_orchestrator import QueryOrchestrator
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter


def test_orchestrator_accepts_rag_adapter() -> None:
    adapter = create_autospec(RAGCapabilityAdapter, instance=True)

    orchestrator = QueryOrchestrator(adapter)

    assert orchestrator._rag_adapter is adapter


def test_build_plan_selects_rag_capability() -> None:
    adapter = create_autospec(RAGCapabilityAdapter, instance=True)
    orchestrator = QueryOrchestrator(adapter)

    plan = orchestrator._build_plan(
        query="What is the leave policy?",
        top_k=5,
    )

    assert isinstance(plan, QueryExecutionPlan)
    assert plan.capability is QueryCapability.RAG
    assert plan.query == "What is the leave policy?"
    assert plan.top_k == 5


def test_build_plan_preserves_custom_top_k() -> None:
    adapter = create_autospec(RAGCapabilityAdapter, instance=True)
    orchestrator = QueryOrchestrator(adapter)

    plan = orchestrator._build_plan(
        query="Explain parental leave",
        top_k=10,
    )

    assert plan.top_k == 10

@pytest.fixture
def execution_context() -> QueryExecutionContext:
    return QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )


@pytest.fixture
def rag_adapter() -> Mock:
    return cast(
        Mock,
        create_autospec(RAGCapabilityAdapter, instance=True),
    )


@pytest.fixture
def orchestrator(rag_adapter: Mock) -> QueryOrchestrator:
    return QueryOrchestrator(
        rag_adapter=cast(RAGCapabilityAdapter, rag_adapter),
    )


@pytest.fixture
def rag_capability_result() -> RAGCapabilityResult:
    return RAGCapabilityResult(
        retrieval_results=(),
        context_package=ContextPackage(
            query="What is the leave policy?",
            chunks=(),
            context_text="Leave policy context",
            token_count=10,
        ),
        generation_result=GenerationResult(
            answer="Employees are entitled to leave.",
            provider="openai",
            model="test-model",
        ),
        citation_sources=(),
    )

"""
Test 1 — Adapter is invoked with the expected context and plan
"""
def test_execute_invokes_rag_adapter(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
    rag_capability_result: RAGCapabilityResult,
) -> None:
    rag_adapter.execute.return_value = rag_capability_result

    orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
        top_k=5,
    )

    expected_plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="What is the leave policy?",
        top_k=5,
    )

    rag_adapter.execute.assert_called_once_with(
        context=execution_context,
        plan=expected_plan,
    )

"""
Test 2 — Successful execution returns typed outcome
"""
def test_execute_returns_successful_outcome(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
    rag_capability_result: RAGCapabilityResult,
) -> None:
    rag_adapter.execute.return_value = rag_capability_result

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert isinstance(outcome, QueryExecutionOutcome)
    assert outcome.context is execution_context
    assert outcome.status is QueryExecutionStatus.SUCCEEDED
    assert outcome.result is rag_capability_result
    assert outcome.error is None

"""
Test 3 — Custom top_k is propagated
"""
def test_execute_preserves_custom_top_k(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
    rag_capability_result: RAGCapabilityResult,
) -> None:
    rag_adapter.execute.return_value = rag_capability_result

    orchestrator.execute(
        context=execution_context,
        query="Explain parental leave",
        top_k=10,
    )

    expected_plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="Explain parental leave",
        top_k=10,
    )

    rag_adapter.execute.assert_called_once_with(
        context=execution_context,
        plan=expected_plan,
    )

"""Test 1 — Adapter exception produces FAILED outcome"""
def test_execute_returns_failed_outcome_on_adapter_exception(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = RuntimeError(
        "RAG pipeline failed"
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "RuntimeError: RAG pipeline failed"
    assert outcome.context is execution_context
    assert outcome.error_code == QueryExecutionErrorCode.EXECUTION_FAILED


"""Test 2 — Failure outcome retains execution context"""
def test_execute_preserves_context_on_failure(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = ValueError(
        "Invalid RAG input"
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="Invalid query",
    )

    assert outcome.context.request_id == "req-001"
    assert outcome.context.execution_id == "exec-001"
    assert outcome.context.tenant_id == "tenant-001"
    assert outcome.context.principal_id == "user-001"
    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.error_code == QueryExecutionErrorCode.EXECUTION_FAILED

"""Test 3 — Adapter invoked only once on failure"""
def test_execute_does_not_retry_failed_capability(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = RuntimeError(
        "RAG pipeline failed"
    )

    orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    rag_adapter.execute.assert_called_once()

"""Repeated executions preserve independent contexts and results (_post_init_)"""
def test_execute_preserves_context_and_result_across_repeated_calls(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
    rag_capability_result: RAGCapabilityResult,
) -> None:
    second_context = QueryExecutionContext(
        request_id="req-002",
        execution_id="exec-002",
        tenant_id="tenant-002",
        principal_id="user-002",
    )

    second_result = RAGCapabilityResult(
        retrieval_results=(),
        context_package=ContextPackage(
            query="Explain parental leave",
            chunks=(),
            context_text="Parental leave context",
            token_count=12,
        ),
        generation_result=GenerationResult(
            answer="Employees are entitled to parental leave.",
            provider="openai",
            model="test-model",
        ),
        citation_sources=(),
    )

    rag_adapter.execute.side_effect = [
        rag_capability_result,
        second_result,
    ]

    first_outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    second_outcome = orchestrator.execute(
        context=second_context,
        query="Explain parental leave",
        top_k=10,
    )

    assert first_outcome.status is QueryExecutionStatus.SUCCEEDED
    assert first_outcome.context is execution_context
    assert first_outcome.result is rag_capability_result
    assert first_outcome.error is None

    assert second_outcome.status is QueryExecutionStatus.SUCCEEDED
    assert second_outcome.context is second_context
    assert second_outcome.result is second_result
    assert second_outcome.error is None

    assert rag_adapter.execute.call_count == 2

"""Failure does not affect a subsequent execution"""

def test_execute_succeeds_after_previous_execution_failed(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
    rag_capability_result: RAGCapabilityResult,
) -> None:
    rag_adapter.execute.side_effect = [
        RuntimeError("RAG pipeline failed"),
        rag_capability_result,
    ]

    first_outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    second_outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert first_outcome.status is QueryExecutionStatus.FAILED
    assert first_outcome.result is None
    assert first_outcome.error == "RuntimeError: RAG pipeline failed"

    assert second_outcome.status is QueryExecutionStatus.SUCCEEDED
    assert second_outcome.result is rag_capability_result
    assert second_outcome.error is None

    assert rag_adapter.execute.call_count == 2
    assert first_outcome.error_code == QueryExecutionErrorCode.EXECUTION_FAILED

"""Citation grounding error"""
def test_execute_preserves_citation_grounding_error_code(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
        message="Generated answer failed citation validation.",
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == (
        "Generated answer failed citation validation."
    )
    assert (
        outcome.error_code
        == QueryExecutionErrorCode.CITATION_GROUNDING
    )
    assert outcome.context is execution_context

"""Generation error"""
def test_execute_preserves_generation_error_code(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.GENERATION,
        message="LLM provider failed.",
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "LLM provider failed."
    assert outcome.error_code == QueryExecutionErrorCode.GENERATION
    assert outcome.context is execution_context

"""Invalid query error"""
def test_execute_preserves_invalid_query_error_code(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    rag_adapter.execute.side_effect = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.INVALID_QUERY,
        message="top_k must be positive.",
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "top_k must be positive."
    assert outcome.error_code == QueryExecutionErrorCode.INVALID_QUERY
    assert outcome.context is execution_context

def test_execute_preserves_capability_error_diagnostics(
    orchestrator: QueryOrchestrator,
    rag_adapter: Mock,
    execution_context: QueryExecutionContext,
) -> None:
    expected_diagnostics = {
        "error_count": 2,
        "unknown_citation_count": 1,
        "malformed_marker_count": 1,
    }

    rag_adapter.execute.side_effect = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
        message="Citation validation failed",
        diagnostics=expected_diagnostics,
    )

    outcome = orchestrator.execute(
        context=execution_context,
        query="What is the leave policy?",
    )

    assert outcome.status == QueryExecutionStatus.FAILED
    assert outcome.error_code == QueryExecutionErrorCode.CITATION_GROUNDING
    assert outcome.diagnostics == expected_diagnostics
