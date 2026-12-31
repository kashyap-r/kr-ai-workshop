from rag_platform.orchestration.models import (
    QueryExecutionContext,
    QueryExecutionPlan,
    RAGCapabilityResult,
)
from rag_platform.query.service import QueryService


class RAGCapabilityAdapter:
    """Adapts the existing RAG QueryService to the orchestration contract."""

    def __init__(self, query_service: QueryService) -> None:
        self._query_service = query_service

    def execute(
        self,
        context: QueryExecutionContext,
        plan: QueryExecutionPlan,
    ) -> RAGCapabilityResult:
        """Execute the RAG capability and return a typed result."""

        retrieval_results, context_package, generation_result, citation_sources = (
            self._query_service.query_with_generation(
                query=plan.query,
                top_k=plan.top_k,
            )
        )

        return RAGCapabilityResult(
            retrieval_results=retrieval_results,
            context_package=context_package,
            generation_result=generation_result,
            citation_sources=citation_sources,
        )
