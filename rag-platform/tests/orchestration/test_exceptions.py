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
