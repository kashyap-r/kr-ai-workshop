from collections.abc import Sequence

from rag_platform.domain.models import DocumentChunk, RetrievalResult
from rag_platform.vector_store import VectorStore


class FakeVectorStore:
    def upsert(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        pass

    def delete(self, ids: Sequence[str]) -> None:
        pass

    def delete_all(self) -> None:
        pass

    def query(
        self,
        embedding: Sequence[float],
        *,
        top_k: int,
    ) -> list[RetrievalResult]:
        return []


def test_vector_store_contract() -> None:
    store: VectorStore = FakeVectorStore()

    store.upsert([], [])

    results = store.query([1.0], top_k=5)

    assert results == []
