from dataclasses import dataclass
from urllib.parse import urlsplit

from rag_platform.domain.models import ContextPackage
from rag_platform.domain.types import ChunkID


class CitationResolutionError(ValueError):
    """Raised when a citation ID cannot be resolved against generation context."""


@dataclass(frozen=True, slots=True)
class CitationSource:
    chunk_id: str
    document_id: str
    source_name: str | None = None
    source_uri: str | None = None
    page: int | None = None
    section: str | None = None


def _optional_text(value: object) -> str | None:
    """Return clean text metadata, ignoring malformed values."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value or None


def _safe_source_uri(value: object) -> str | None:
    """Expose only absolute HTTP(S) URLs, never local paths or other schemes."""
    uri = _optional_text(value)
    if uri is None:
        return None

    # Explicitly reject Windows drive paths and UNC paths before URL parsing.
    if uri.startswith(("\\\\", "//")):
        return None
    if len(uri) >= 3 and uri[1] == ":" and uri[2] in ("\\", "/"):
        return None

    try:
        parsed = urlsplit(uri)
    except ValueError:
        return None

    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    if not parsed.netloc or parsed.username or parsed.password:
        return None
    return uri


def _optional_page(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value if value > 0 else None

    if isinstance(value, str):
        value = value.strip()
        if value.isdigit():
            page = int(value)
            return page if page > 0 else None

    return None


class CitationResolver:
    """Resolve validated chunk IDs to source metadata from generation context."""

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

            chunk = chunks_by_id.get(ChunkID(chunk_id))
            if chunk is None:
                raise CitationResolutionError(
                    f"Citation chunk ID is not present in generation context: {chunk_id}"
                )

            metadata = chunk.metadata
            resolved.append(
                CitationSource(
                    chunk_id=str(chunk.chunk_id),
                    document_id=str(chunk.document_id),
                    source_name=(
                        _optional_text(metadata.get("source_name"))
                        or _optional_text(metadata.get("file_name"))
                    ),
                    source_uri=_safe_source_uri(metadata.get("source_uri")),
                    page=_optional_page(metadata.get("page")),
                    section=_optional_text(metadata.get("section")),
                )
            )
            seen.add(chunk_id)

        return tuple(resolved)
