from dataclasses import FrozenInstanceError

import pytest

from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
)
from rag_platform.orchestration.models import (
    QueryCapability,
    QueryExecutionContext,
    QueryExecutionErrorCode,
    QueryExecutionOutcome,
    QueryExecutionPlan,
    QueryExecutionStatus,
    RAGCapabilityResult,
)


def _make_context() -> QueryExecutionContext:
    return QueryExecutionContext(
        request_id="req-test-001",
        execution_id="exec-test-001",
        tenant_id="tenant-test",
        principal_id="user-test",
    )

def test_execution_status_values() -> None:
    assert QueryExecutionStatus.PENDING.value == "pending"
    assert QueryExecutionStatus.RUNNING.value == "running"
    assert QueryExecutionStatus.SUCCEEDED.value == "succeeded"
    assert QueryExecutionStatus.FAILED.value == "failed"


def test_execution_status_is_string_compatible() -> None:
    status = QueryExecutionStatus.SUCCEEDED

    assert status == "succeeded"
    assert str(status) == "succeeded"
    assert status.value == "succeeded"

def test_execution_context_creation() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
        tenant_id="tenant-a",
        principal_id="user-789"
    )

    assert context.request_id == "req-123"
    assert context.execution_id == "exec-456"
    assert context.tenant_id == "tenant-a"
    assert context.principal_id == "user-789"


def test_execution_context_optional_metadata() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
    )

    assert context.tenant_id is None
    assert context.principal_id is None

def test_execution_context_is_immutable() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
    )

    with pytest.raises(FrozenInstanceError):
        context.request_id = "req-changed"  # type: ignore[misc]

def test_execution_plan_creation() -> None:
    plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="What is the leave policy?",
        top_k=10,
    )

    assert plan.capability == QueryCapability.RAG
    assert plan.query == "What is the leave policy?"
    assert plan.top_k == 10


def test_execution_plan_default_top_k() -> None:
    plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="What is the leave policy?",
    )

    assert plan.top_k == 5


def test_execution_plan_is_immutable() -> None:
    plan = QueryExecutionPlan(
        capability=QueryCapability.RAG,
        query="What is the leave policy?",
    )

    with pytest.raises(FrozenInstanceError):
        plan.query = "Changed query"  # type: ignore[misc]

def test_execution_outcome_success() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="RAG response",
    )

    assert outcome.context == context
    assert outcome.status == QueryExecutionStatus.SUCCEEDED
    assert outcome.result == "RAG response"
    assert outcome.error is None


def test_execution_outcome_failure() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.FAILED,
        error="Capability execution failed",
        error_code=QueryExecutionErrorCode.EXECUTION_FAILED,
    )

    assert outcome.context == context
    assert outcome.status == QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "Capability execution failed"


def test_execution_outcome_is_immutable() -> None:
    context = QueryExecutionContext(
        request_id="req-123",
        execution_id="exec-456",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="RAG response",
    )

    with pytest.raises(FrozenInstanceError):
        outcome.status = QueryExecutionStatus.FAILED  # type: ignore[misc]

"""
Adding the below tests
    - An empty retrieval result sequence.
    - A minimal ContextPackage.
    - A minimal GenerationResult.
    - An empty citation tuple.
"""
"""
What it verifies: the model retains existing RAG contracts without transforming
or losing data.
"""
def test_rag_capability_result_preserves_fields() -> None:
    context_package = ContextPackage(
        query="What is the leave policy?",
        chunks=(),
        context_text="Leave policy context",
        token_count=10,
    )

    generation_result = GenerationResult(
        answer="Employees are entitled to leave.",
        provider="openai",
        model="test-model",
    )

    citation_sources = (
        CitationSource(
            chunk_id="chunk-001",
            document_id="doc-001",
            source_name="leave-policy.md",
        ),
    )

    result = RAGCapabilityResult(
        retrieval_results=(),
        context_package=context_package,
        generation_result=generation_result,
        citation_sources=citation_sources,
    )

    assert result.retrieval_results == ()
    assert result.context_package is context_package
    assert result.generation_result is generation_result
    assert result.citation_sources == citation_sources

"""
What it verifies: callers can access the structured result directly instead of
relying on tuple indexes.
"""
def test_rag_capability_result_exposes_named_fields() -> None:
    result = RAGCapabilityResult(
        retrieval_results=(),
        context_package=ContextPackage(
            query="test",
            chunks=(),
            context_text="",
            token_count=0,
        ),
        generation_result=GenerationResult(
            answer="test answer",
            provider="openai",
            model="test-model",
        ),
        citation_sources=(),
    )

    assert result.generation_result.answer == "test answer"
    assert result.context_package.query == "test"
    assert result.citation_sources == ()


"""
What it verifies: the result object's field references cannot be reassigned
after construction.
"""

def test_rag_capability_result_is_immutable() -> None:
    result = RAGCapabilityResult(
        retrieval_results=(),
        context_package=ContextPackage(
            query="test",
            chunks=(),
            context_text="",
            token_count=0,
        ),
        generation_result=GenerationResult(
            answer="test answer",
            provider="openai",
            model="test-model",
        ),
        citation_sources=(),
    )

    with pytest.raises(FrozenInstanceError):
        result.generation_result = GenerationResult(  # type: ignore[misc]
            answer="changed",
            provider="openai",
            model="test-model",
        )

"""1. Valid success outcome"""
def test_query_execution_outcome_accepts_valid_success() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="RAG response",
        error=None,
    )

    assert outcome.status is QueryExecutionStatus.SUCCEEDED
    assert outcome.result == "RAG response"
    assert outcome.error is None


"""Valid failure outcome"""
def test_query_execution_outcome_accepts_valid_failure() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.FAILED,
        result=None,
        error="RuntimeError: RAG execution failed",
        error_code=QueryExecutionErrorCode.GENERATION,
    )

    assert outcome.status is QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "RuntimeError: RAG execution failed"

"""Invalid success: missing result"""
def test_query_execution_outcome_rejects_success_without_result() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.SUCCEEDED,
            result=None,
            error=None,
        )

"""Invalid success: error present"""
def test_query_execution_outcome_rejects_success_with_error() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.SUCCEEDED,
            result="RAG response",
            error="Unexpected error",
        )

"""Invalid failure: result present"""
def test_query_execution_outcome_rejects_failure_with_result() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.FAILED,
            result="RAG response",
            error="Execution failed",
        )

"""Invalid failure: missing error"""
def test_query_execution_outcome_rejects_failure_without_error() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.FAILED,
            result=None,
            error=None,
        )

"""Reject PENDING as a terminal outcome"""
def test_query_execution_outcome_rejects_pending_status() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.PENDING,
            result="RAG response",
            error=None,
        )

"""Reject RUNNING as a terminal outcome"""
def test_query_execution_outcome_rejects_running_status() -> None:
    context = QueryExecutionContext(
        request_id="req-001",
        execution_id="exec-001",
    )

    with pytest.raises(ValueError):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.RUNNING,
            result="RAG response",
            error=None,
        )
"""Valid failed outcome"""

def test_failed_outcome_accepts_error_and_error_code() -> None:
    context = _make_context()
    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.FAILED,
        error="GenerationError: model unavailable",
        error_code=QueryExecutionErrorCode.GENERATION,
    )

    assert outcome.status == QueryExecutionStatus.FAILED
    assert outcome.result is None
    assert outcome.error == "GenerationError: model unavailable"
    assert outcome.error_code == QueryExecutionErrorCode.GENERATION

"""Failed outcome missing error code"""

def test_failed_outcome_requires_error_code() -> None:
    context = _make_context()

    with pytest.raises(
        ValueError,
        match="FAILED outcome must contain an error code",
    ):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.FAILED,
            error="GenerationError: model unavailable",
        )

"""Failed outcome missing error message"""
@pytest.mark.parametrize("error", [None, "", "   "])
def test_failed_outcome_requires_non_empty_error(error: str | None) -> None:
    context = _make_context()

    with pytest.raises(
        ValueError,
        match="FAILED outcome must contain a non-empty error",
    ):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.FAILED,
            error=error,
            error_code=QueryExecutionErrorCode.GENERATION,
        )

"""Failed outcome cannot contain result"""
def test_failed_outcome_rejects_result() -> None:
    context = _make_context()

    with pytest.raises(
        ValueError,
        match="FAILED outcome must not contain a result",
    ):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.FAILED,
            result="unexpected result",
            error="Execution failed",
            error_code=QueryExecutionErrorCode.EXECUTION_FAILED,
        )

"""Successful outcome cannot contain error code"""
def test_succeeded_outcome_rejects_error_code() -> None:
    context = _make_context()

    with pytest.raises(
        ValueError,
        match="SUCCEEDED outcome must not contain an error code",
    ):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.SUCCEEDED,
            result="answer",
            error_code=QueryExecutionErrorCode.GENERATION,
        )

"""Successful outcome cannot contain error message"""
def test_succeeded_outcome_rejects_error() -> None:
    context = _make_context()

    with pytest.raises(
        ValueError,
        match="SUCCEEDED outcome must not contain an error",
    ):
        QueryExecutionOutcome[str](
            context=context,
            status=QueryExecutionStatus.SUCCEEDED,
            result="answer",
            error="Unexpected error",
        )

"""enum values remain stable"""
def test_query_execution_error_code_values() -> None:
    assert QueryExecutionErrorCode.CITATION_GROUNDING.value == (
        "citation_grounding"
    )
    assert QueryExecutionErrorCode.GENERATION.value == "generation"
    assert QueryExecutionErrorCode.INVALID_QUERY.value == "invalid_query"
    assert QueryExecutionErrorCode.EXECUTION_FAILED.value == (
        "execution_failed"
    )

def test_outcome_preserves_diagnostics() -> None:
    context = QueryExecutionContext(
        request_id="request-001",
        execution_id="execution-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )
    diagnostics = {
        "error_count": 2,
        "unknown_citation_count": 1,
        "malformed_marker_count": 1,
    }

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="Answer",
        diagnostics=diagnostics,
    )

    assert outcome.diagnostics == diagnostics


def test_outcome_diagnostics_default_to_empty_mapping() -> None:
    context = QueryExecutionContext(
        request_id="request-001",
        execution_id="execution-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="Answer",
    )

    assert outcome.diagnostics == {}


def test_outcome_diagnostics_are_immutable() -> None:
    context = QueryExecutionContext(
        request_id="request-001",
        execution_id="execution-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="Answer",
        diagnostics={"error_count": 2},
    )

    with pytest.raises(TypeError):
        outcome.diagnostics["error_count"] = 5  # type: ignore[index]


def test_outcome_diagnostics_defensively_copy_input_mapping() -> None:
    context = QueryExecutionContext(
        request_id="request-001",
        execution_id="execution-001",
        tenant_id="tenant-001",
        principal_id="user-001",
    )
    diagnostics: dict[str, int] = {"error_count": 2}

    outcome = QueryExecutionOutcome[str](
        context=context,
        status=QueryExecutionStatus.SUCCEEDED,
        result="Answer",
        diagnostics=diagnostics,
    )

    diagnostics["error_count"] = 10
    diagnostics["new_count"] = 3

    assert outcome.diagnostics == {"error_count": 2}
