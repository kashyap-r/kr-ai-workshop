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
from rag_platform.orchestration.rag_adapter import RAGCapabilityAdapter


class QueryOrchestrator:
    """Coordinates capability execution for a query."""

    def __init__(
        self,
        rag_adapter: RAGCapabilityAdapter,
    ) -> None:
        self._rag_adapter = rag_adapter

    def _build_plan(
        self,
        query: str,
        top_k: int,
    ) -> QueryExecutionPlan:
        """Build the initial deterministic RAG execution plan."""

        return QueryExecutionPlan(
            capability=QueryCapability.RAG,
            query=query,
            top_k=top_k,
        )

    def execute(
        self,
        context: QueryExecutionContext,
        query: str,
        top_k: int = 5,
    ) -> QueryExecutionOutcome[RAGCapabilityResult]:
        """Execute the query through the selected capability."""

        plan = self._build_plan(
            query=query,
            top_k=top_k,
        )

        try:
            result = self._rag_adapter.execute(
                context=context,
                plan=plan,
            )

        except QueryCapabilityError as exc:
            return QueryExecutionOutcome(
                context=context,
                status=QueryExecutionStatus.FAILED,
                error=str(exc),
                error_code=exc.error_code,
                diagnostics=exc.diagnostics,
            )

        except Exception as exc:
            return QueryExecutionOutcome(
                context=context,
                status=QueryExecutionStatus.FAILED,
                result=None,
                error=f"{type(exc).__name__}: {exc}",
                error_code=QueryExecutionErrorCode.EXECUTION_FAILED,
            )

        return QueryExecutionOutcome(
            context=context,
            status=QueryExecutionStatus.SUCCEEDED,
            result=result,
            error=None,
        )
