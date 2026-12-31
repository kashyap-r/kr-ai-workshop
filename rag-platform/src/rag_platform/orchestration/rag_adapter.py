from rag_platform.generation.errors import GenerationError
from rag_platform.orchestration.exceptions import QueryCapabilityError
from rag_platform.orchestration.models import (
    QueryExecutionContext,
    QueryExecutionErrorCode,
    QueryExecutionPlan,
    RAGCapabilityResult,
)
from rag_platform.query.service import (
    CitationGroundingError,
    QueryService,
)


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

        try:
            (
                retrieval_results,
                context_package,
                generation_result,
                citation_sources,
            ) = self._query_service.query_with_generation(
                query=plan.query,
                top_k=plan.top_k,
            )

        except CitationGroundingError as exc:
            raise QueryCapabilityError(
                error_code=QueryExecutionErrorCode.CITATION_GROUNDING,
                message=str(exc),
                diagnostics={
                    "error_count": len(exc.validation.errors),
                    "unknown_citation_count": len(exc.validation.unknown_chunk_ids),
                    "malformed_marker_count": len(exc.validation.malformed_markers),
                },
            ) from exc

        except GenerationError as exc:
            raise QueryCapabilityError(
                error_code=QueryExecutionErrorCode.GENERATION,
                message=str(exc),
            ) from exc

        except ValueError as exc:
            raise QueryCapabilityError(
                error_code=QueryExecutionErrorCode.INVALID_QUERY,
                message=str(exc),
            ) from exc

        return RAGCapabilityResult(
            retrieval_results=retrieval_results,
            context_package=context_package,
            generation_result=generation_result,
            citation_sources=citation_sources,
        )
