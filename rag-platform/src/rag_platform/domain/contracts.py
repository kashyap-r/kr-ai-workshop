from collections.abc import Sequence
from typing import Protocol

from rag_platform.domain.models import (
    ContextPackage,
    DocumentChunk,
    GenerationConfig,
    GenerationPrompt,
    GenerationResult,
    ParsedDocument,
    RetrievalResult,
    SourceDocument,
)

"""Behavioral contracts for RAG processing components."""
"""
M11 Update: Update generator to consume M10 Output and return structured
    generation metadata
    - Generator — application-level generation orchestration.
    - ModelClient — communication with a specific LLM provider through a common
    contract.
"""


class Parser(Protocol):
    """Parse a source document into normalized text and metadata."""

    def parse(self, document: SourceDocument) -> ParsedDocument:
        ...


class Chunker(Protocol):
    """Split a parsed document into retrieval-ready chunks."""

    def chunk(self, document: ParsedDocument) -> Sequence[DocumentChunk]:
        ...


class Embedder(Protocol):
    """Generate vector embeddings for text."""

    def embed(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        ...


class Retriever(Protocol):
    """Retrieve candidate chunks for a user query."""

    def retrieve(self, query: str, *, top_k: int = 5) -> Sequence[RetrievalResult]:
        ...


class ResultFusion(Protocol):
    """Fuse ranked result sets produced by multiple retrievers."""

    def fuse(
        self,
        result_sets: Sequence[Sequence[RetrievalResult]],
        *,
        top_k: int = 5,
    ) -> Sequence[RetrievalResult]:
        ...


class SparseIndex(Protocol):
    """Lifecycle contract for a persisted sparse retrieval index."""

    def upsert(self, chunks: Sequence[DocumentChunk]) -> None:
        ...

    def delete(self, ids: Sequence[str]) -> None:
        ...

    def delete_all(self) -> None:
        ...

    def save(self) -> None:
        ...


class Reranker(Protocol):
    """Rerank retrieved candidates against the query."""

    def rerank(
        self,
        query: str,
        context: Sequence[RetrievalResult],
    ) -> Sequence[RetrievalResult]:
        ...


class Generator(Protocol):
    """Generate an answer from an assembled context package."""

    def generate(self, context: ContextPackage) -> GenerationResult:
        ...



class SourceReader(Protocol):
    """Read raw documents from a configured source."""

    def read(self) -> Sequence[SourceDocument]:
        ...

""" Added the below definitions as part of Context Assembly"""
class TokenCounter(Protocol):
    """Count tokens for context-budget management."""

    def count(self, text: str) -> int:
        ...


class ContextAssemblerContract(Protocol):
    """Assemble ranked retrieval results into bounded LLM context."""

    def assemble(
        self,
        query: str,
        results: Sequence[RetrievalResult],
    ) -> ContextPackage:
        ...


class ModelClient(Protocol):
    """Provider-neutral contract for LLM text generation."""

    def generate(
        self,
        prompt: GenerationPrompt,
        config: GenerationConfig,
    ) -> GenerationResult:
        ...
