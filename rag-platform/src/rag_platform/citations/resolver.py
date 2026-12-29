from dataclasses import dataclass

from rag_platform.domain.models import ContextPackage


@dataclass(frozen=True, slots=True)
class CitationSource:
    chunk_id: str
    document_id: str
    source_name: str | None = None
    source_uri: str | None = None
    page: int | None = None
    section: str | None = None


class CitationResolver:
    """Resolve valid chunk IDs to trusted context and source metadata."""

    def resolve(
        self,
        chunk_ids: tuple[str, ...],
        context: ContextPackage,
    ) -> tuple[CitationSource, ...]:
        chunks_by_id = {
            context_chunk.chunk.chunk_id: context_chunk.chunk
            for context_chunk in context.chunks
        }

        resolved: list[CitationSource] = []
        seen: set[str] = set()

        for chunk_id in chunk_ids:
            if chunk_id in seen:
                continue

            chunk = chunks_by_id.get(chunk_id)

            if chunk is None:
                continue

            metadata = chunk.metadata

            source_uri = metadata.get("source_uri")

            # Do not expose local absolute filesystem paths.
            if source_uri and source_uri.startswith("/"):
                source_uri = None

            resolved.append(
                CitationSource(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    source_name=metadata.get("source_name")
                    or metadata.get("file_name"),
                    source_uri=source_uri,
                    page=metadata.get("page"),
                    section=metadata.get("section"),
                )
            )

            seen.add(chunk_id)

        return tuple(resolved)