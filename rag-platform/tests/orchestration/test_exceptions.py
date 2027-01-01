import pytest

from rag_platform.orchestration.exceptions import QueryCapabilityError
from rag_platform.orchestration.models import QueryExecutionErrorCode


@pytest.mark.parametrize(
    ("error_code", "message"),
    [
        (
            QueryExecutionErrorCode.CITATION_GROUNDING,
            "Citation validation failed",
        ),
        (
            QueryExecutionErrorCode.GENERATION,
            "Generation failed",
        ),
        (
            QueryExecutionErrorCode.INVALID_QUERY,
            "Invalid query",
        ),
        (
            QueryExecutionErrorCode.EXECUTION_FAILED,
            "Unexpected execution failure",
        ),
    ],
)
def test_query_capability_error_preserves_code_and_message(
    error_code: QueryExecutionErrorCode,
    message: str,
) -> None:
    error = QueryCapabilityError(error_code, message)

    assert error.error_code == error_code
    assert str(error) == message

"""Diagnostics are preserved"""
def test_query_capability_error_preserves_diagnostics() -> None:
    diagnostics = {
        "error_count": 2,
        "unknown_citation_count": 1,
        "malformed_marker_count": 1,
    }

    error = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
        message="Citation validation failed",
        diagnostics=diagnostics,
    )

    assert error.diagnostics == diagnostics

"""Diagnostics are immutable"""
def test_query_capability_error_diagnostics_are_immutable() -> None:
    error = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
        message="Citation validation failed",
        diagnostics={"error_count": 2},
    )

    with pytest.raises(TypeError):
        error.diagnostics["error_count"] = 5  # type: ignore[index]

"""Source mapping cannot mutate stored diagnostics"""

def test_query_capability_error_copies_diagnostics() -> None:
    diagnostics = {"error_count": 2}

    error = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
        message="Citation validation failed",
        diagnostics=diagnostics,
    )

    diagnostics["error_count"] = 10

    assert error.diagnostics["error_count"] == 2

"""Empty diagnostics are supported"""
def test_query_capability_error_defaults_to_empty_diagnostics() -> None:
    error = QueryCapabilityError(
        error_code=QueryExecutionErrorCode.GENERATION,
        message="Generation failed",
    )

    assert error.diagnostics == {}

