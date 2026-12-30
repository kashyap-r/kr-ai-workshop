from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ParsedCitation:
    chunk_id: str


@dataclass(frozen=True, slots=True)
class CitationParseResult:
    citations: tuple[ParsedCitation, ...]
    malformed_markers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CitationValidationResult:
    is_valid: bool
    cited_chunk_ids: tuple[str, ...]
    unknown_chunk_ids: tuple[str, ...]
    malformed_markers: tuple[str, ...]
    errors: tuple[str, ...]
