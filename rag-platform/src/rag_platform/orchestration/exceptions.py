from rag_platform.orchestration.models import QueryExecutionErrorCode


class QueryCapabilityError(Exception):
    """Normalized failure raised by a query capability."""

    def __init__(
        self,
        error_code: QueryExecutionErrorCode,
        message: str,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
