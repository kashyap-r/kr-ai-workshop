from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType

from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
    RetrievalResult,
)

"""
Change #1: Added error_code: QueryExecutionErrorCode | None = None

"""
class QueryExecutionStatus(StrEnum):
    """Lifecycle state of a query orchestration execution."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"

@dataclass(frozen=True)
class QueryExecutionContext:
    """Trusted metadata associated with one query orchestration execution."""

    request_id: str
    execution_id: str
    tenant_id: str | None = None
    principal_id: str | None = None

class QueryCapability(StrEnum):
    """Capabilities available to the query orchestrator."""

    RAG = "rag"

@dataclass(frozen=True)
class QueryExecutionPlan:
    """Deterministic plan describing a query capability invocation."""

    capability: QueryCapability
    query: str
    top_k: int = 5

@dataclass(frozen=True)
class QueryExecutionOutcome[T]:
    """Normalized outcome of a query orchestration execution."""

    context: QueryExecutionContext
    status: QueryExecutionStatus
    result: T | None = None
    error: str | None = None
    error_code: QueryExecutionErrorCode | None = None
    diagnostics: Mapping[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "diagnostics",
            MappingProxyType(dict(self.diagnostics)),
        )
        if self.status == QueryExecutionStatus.SUCCEEDED:
            if self.result is None:
                raise ValueError(
                    "SUCCEEDED outcome must contain a result."
                )
            if self.error is not None:
                raise ValueError(
                    "SUCCEEDED outcome must not contain an error."
                )
            if self.error_code is not None:
                raise ValueError(
                    "SUCCEEDED outcome must not contain an error code."
                )

        elif self.status == QueryExecutionStatus.FAILED:
            if self.result is not None:
                raise ValueError(
                    "FAILED outcome must not contain a result."
                )
            if self.error is None or not self.error.strip():
                raise ValueError(
                    "FAILED outcome must contain a non-empty error."
                )
            if self.error_code is None:
                raise ValueError(
                    "FAILED outcome must contain an error code."
                )

        else:
            raise ValueError(
                "QueryExecutionOutcome must represent a terminal status "
                "(SUCCEEDED or FAILED)."
            )

@dataclass(frozen=True)
class RAGCapabilityResult:
    """Normalized result produced by the RAG orchestration capability."""

    retrieval_results: Sequence[RetrievalResult]
    context_package: ContextPackage
    generation_result: GenerationResult
    citation_sources: tuple[CitationSource, ...]

class QueryExecutionErrorCode(StrEnum):
    CITATION_GROUNDING = "citation_grounding"
    GENERATION = "generation"
    INVALID_QUERY = "invalid_query"
    EXECUTION_FAILED = "execution_failed"
