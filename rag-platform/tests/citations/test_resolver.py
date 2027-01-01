from collections.abc import Mapping
from typing import cast

import pytest

from rag_platform.citations.resolver import (
    CitationResolutionError,
    CitationResolver,
)
from rag_platform.domain.models import (
    ContextChunk,
    ContextPackage,
    DocumentChunk,
)
from rag_platform.domain.types import ChunkID, DocumentID


def make_context(
    metadata: Mapping[str, object] | None = None,
) -> ContextPackage:
    chunk = DocumentChunk(
        chunk_id=ChunkID("chunk-1"),
        document_id=DocumentID("doc-1"),
        document_version=1,
        chunking_version="test",
        text="sample evidence",
        metadata=cast(Mapping[str, str], metadata or {}),
        sequence_number=0,
        start_offset=0,
        end_offset=15,
    )

    return ContextPackage(
        query="test query",
        chunks=(
            ContextChunk(
                chunk=chunk,
                score=1.0,
                rank=1,
                token_count=3,
            ),
        ),
        context_text="sample evidence",
        token_count=3,
    )

def test_resolves_citation_from_exact_context_and_safe_metadata() -> None:
    context = make_context({
        "source_name": "Policy.pdf",
        "source_uri": "https://docs.example.org/policy",
        "page": 4,
        "section": "Remote Work",
    })

    resolved = CitationResolver().resolve(("chunk-1",), context)

    assert len(resolved) == 1
    assert resolved[0].chunk_id == "chunk-1"
    assert resolved[0].document_id == "doc-1"
    assert resolved[0].source_name == "Policy.pdf"
    assert resolved[0].source_uri == "https://docs.example.org/policy"
    assert resolved[0].page == 4
    assert resolved[0].section == "Remote Work"


def test_unknown_chunk_id_raises_instead_of_silently_dropping() -> None:
    with pytest.raises(CitationResolutionError, match="not present"):
        CitationResolver().resolve(("missing-chunk",), make_context())


def test_duplicate_chunk_ids_are_resolved_once_in_input_order() -> None:
    resolved = CitationResolver().resolve(
        ("chunk-1", "chunk-1"), make_context()
    )
    assert [source.chunk_id for source in resolved] == ["chunk-1"]


@pytest.mark.parametrize(
    "uri",
    [
        "/Users/alice/private.pdf",
        "C:\\Users\\alice\\private.pdf",
        "\\\\server\\share\\private.pdf",
        "file:///tmp/private.pdf",
        "javascript:alert(1)",
        "https://user:password@example.org/private",
        "https://",
    ],
)
def test_rejects_local_paths_and_unsafe_uri_values(uri: str) -> None:
    resolved = CitationResolver().resolve(
        ("chunk-1",), make_context({"source_uri": uri})
    )
    assert resolved[0].source_uri is None


@pytest.mark.parametrize("uri", [None, 17, {"url": "https://example.org"}])
def test_non_string_uri_is_ignored(uri: object) -> None:
    resolved = CitationResolver().resolve(
        ("chunk-1",), make_context({"source_uri": uri})
    )
    assert resolved[0].source_uri is None


def test_malformed_optional_metadata_is_ignored() -> None:
    resolved = CitationResolver().resolve(
        ("chunk-1",),
        make_context({
            "source_name": 12,
            "file_name": "  fallback.txt  ",
            "page": True,
            "section": ["not", "text"],
        }),
    )
    source = resolved[0]
    assert source.source_name == "fallback.txt"
    assert source.page is None
    assert source.section is None


def test_empty_citation_list_returns_empty_tuple() -> None:
    assert CitationResolver().resolve((), make_context()) == ()
