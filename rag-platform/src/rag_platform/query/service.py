from collections.abc import Sequence

from rag_platform.citations.models import CitationValidationResult
from rag_platform.citations.parser import CitationParser
from rag_platform.citations.resolver import (
    CitationResolver,
    CitationSource,
)
from rag_platform.citations.validator import CitationValidator
from rag_platform.context import ContextAssembler
from rag_platform.domain.contracts import Generator, Reranker, Retriever
from rag_platform.domain.models import ContextPackage, GenerationResult, RetrievalResult
from rag_platform.logging import configure_logging
from rag_platform.query.hybrid import HybridQueryUnderstanding
from rag_platform.query.models import (
    QueryContext,
    QueryUnderstandingMode,
    QueryUnderstandingRequest,
    QueryUnderstandingResult,
)

logger = configure_logging(
    logger_name=__name__,
    log_file="logs/query_service.log",
)

class CitationGroundingError(RuntimeError):
    """Raised when generated citations fail validation."""

    def __init__(
        self,
        validation: CitationValidationResult,
    ) -> None:
        self.validation = validation
        super().__init__(
            "Generated answer failed citation validation."
        )

class QueryService:
    """Application service for query understanding, retrieval, reranking, and context assembly."""

    def __init__(
        self,
        retriever: Retriever,
        reranker: Reranker,
        query_understanding: HybridQueryUnderstanding | None = None,
        context_assembler: ContextAssembler | None = None,
        generator: Generator | None = None,
        citation_parser: CitationParser | None = None,
        citation_validator: CitationValidator | None = None,
        citation_resolver: CitationResolver | None = None,
    ) -> None:
        self._retriever = retriever
        self._reranker = reranker
        self._query_understanding = (
            query_understanding or HybridQueryUnderstanding()
        )
        self._context_assembler = (
            context_assembler or ContextAssembler()
        )
        self._generator = generator
        self._citation_parser = (citation_parser or CitationParser())
        self._citation_validator = (citation_validator or CitationValidator())
        self._citation_resolver = (citation_resolver or CitationResolver())

    def understand(
        self,
        query: str,
        *,
        context: QueryContext | None = None,
        mode: QueryUnderstandingMode = QueryUnderstandingMode.AUTO,
    ) -> QueryUnderstandingResult:
        """Understand the query before retrieval."""

        if not query.strip():
            raise ValueError("query must not be empty.")

        return self._query_understanding.understand(
            QueryUnderstandingRequest(
                query=query,
                context=context,
                mode=mode,
            )
        )

    def query(
        self,
        query: str,
        *,
        top_k: int = 5,
        context: QueryContext | None = None,
        mode: QueryUnderstandingMode = QueryUnderstandingMode.AUTO,
    ) -> Sequence[RetrievalResult]:
        """Execute query understanding, retrieval, and reranking."""

        if not query.strip():
            raise ValueError("query must not be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be positive.")

        understanding = self.understand(
            query,
            context=context,
            mode=mode,
        )

        logger.info(
            "query_understanding_selected",
            extra={
                "strategy": understanding.strategy.value,
                "intent": understanding.intent,
                "entity_count": len(understanding.entities),
                "filter_count": len(understanding.filters),
                "expanded_query_count": len(
                    understanding.expanded_queries
                ),
                "fallback_used": understanding.fallback_used,
            },
        )

        candidates = self._retriever.retrieve(
            understanding.retrieval_query,
            top_k=top_k * 4,
        )

        logger.info(
            "retrieval_completed",
            extra={
                "candidate_count": len(candidates),
                "requested_top_k": top_k,
            },
        )

        reranked = self._reranker.rerank(
            query,
            candidates,
        )

        results = list(reranked[:top_k])

        logger.info(
            "reranking_completed",
            extra={
                "candidate_count": len(candidates),
                "reranked_count": len(reranked),
                "returned_count": len(results),
            },
        )

        return results

    def query_with_context(
        self,
        query: str,
        *,
        top_k: int = 5,
        context: QueryContext | None = None,
        mode: QueryUnderstandingMode = QueryUnderstandingMode.AUTO,
    ) -> tuple[Sequence[RetrievalResult], ContextPackage]:
        """Execute the M9 query pipeline and assemble M10 context."""

        results = self.query(
            query,
            top_k=top_k,
            context=context,
            mode=mode,
        )

        context_package = self._context_assembler.assemble(
            query=query,
            results=results,
        )

        logger.info(
            "context_assembled",
            extra={
                "result_count": len(results),
                "context_chunk_count": len(
                    context_package.chunks
                ),
                "context_token_count": (
                    context_package.token_count
                ),
            },
        )
        return results, context_package

    def query_with_generation(
        self,
        query: str,
        top_k: int | None = None,
    ) -> tuple[
        Sequence[RetrievalResult],
        ContextPackage,
        GenerationResult,
        tuple[CitationSource, ...],
    ]:
        """Execute retrieval, context assembly, and answer generation."""

        if self._generator is None:
            raise RuntimeError(
                "Answer generation is not configured for this QueryService."
            )

        results, context_package = self.query_with_context(
            query=query,
            top_k=5 if top_k is None else top_k,
        )

        generation_result = self._generator.generate(context=context_package,)

        # M12: Parse citation markers from generated answer.
        parsed_citations = self._citation_parser.parse(generation_result.answer,)

        # Validate citations against the exact context passed to generation.
        validation = self._citation_validator.validate(parsed=parsed_citations,
                                                       context=context_package,)

        if not validation.is_valid:
            logger.warning(
                "citation_validation_failed",
                extra={
                    "error_count": len(validation.errors),
                    "unknown_citation_count": len(
                        validation.unknown_chunk_ids
                    ),
                    "malformed_marker_count": len(
                        validation.malformed_markers
                    ),
                },
            )

            raise CitationGroundingError(validation)

        # Resolve validated chunk IDs into trusted source metadata.
        citation_sources = self._citation_resolver.resolve(
            validation.cited_chunk_ids,
            context_package,
        )

        logger.info(
            "citations_resolved",
            extra={
                "citation_count": len(citation_sources),
            },
        )

        return (
            results,
            context_package,
            generation_result,
            citation_sources,
        )
