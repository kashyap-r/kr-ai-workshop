from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from rag_platform.citations.resolver import CitationSource
from rag_platform.domain.models import (
    ContextPackage,
    GenerationResult,
    RetrievalResult,
)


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

@dataclass(frozen=True)
class RAGCapabilityResult:
    """Normalized result produced by the RAG orchestration capability."""

    retrieval_results: Sequence[RetrievalResult]
    context_package: ContextPackage
    generation_result: GenerationResult
    citation_sources: tuple[CitationSource, ...]
