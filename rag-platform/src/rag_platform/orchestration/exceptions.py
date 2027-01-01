from collections.abc import Mapping
from types import MappingProxyType

from rag_platform.orchestration.models import QueryExecutionErrorCode


class QueryCapabilityError(Exception):
    """Normalized failure raised by a query capability."""

    def __init__(
        self,
        error_code: QueryExecutionErrorCode,
        message: str,
        diagnostics: Mapping[str, int] | None = None,
    ) -> None:
        super().__init__(message)

        self.error_code = error_code
        self.diagnostics: Mapping[str, int] = MappingProxyType(
            dict(diagnostics or {})
        )

