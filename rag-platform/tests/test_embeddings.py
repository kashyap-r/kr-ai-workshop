from collections.abc import Sequence

from rag_platform.embeddings import (
    SentenceTransformerEmbeddingModel,
)
from rag_platform.embeddings.base import EmbeddingModel


class FakeEmbeddingModel:
    def embed(
        self,
        texts: Sequence[str],
    ) -> Sequence[Sequence[float]]:
        return [[float(len(text))] for text in texts]

def test_embedding_model_contract() -> None:
    model: EmbeddingModel = FakeEmbeddingModel()
    vectors = model.embed(["hello", "hello world"])
    assert vectors == [[5.0], [11.0]]

def test_sentence_transformer_embedding_model() -> None:
    model = SentenceTransformerEmbeddingModel(
        "BAAI/bge-small-en-v1.5"
    )

    vectors = model.embed(
        ["What is the leave policy?"]
    )

    assert len(vectors) == 1
    assert len(vectors[0]) == 384
