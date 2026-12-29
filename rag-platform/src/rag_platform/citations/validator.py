from rag_platform.citations.models import (
    CitationParseResult,
    CitationValidationResult,
)
from rag_platform.domain.models import ContextPackage

"""
Note: the validator checks IDs against the chunks inside the exact 
ContextPackage passed to generation.

A chunk retrieved earlier but dropped by context assembly is not a 
valid citation.
"""
class CitationValidator:
    """Validate citations against the context supplied to generation."""

    def validate(
        self,
        parsed: CitationParseResult,
        context: ContextPackage,
    ) -> CitationValidationResult:
        allowed_chunk_ids = {
            context_chunk.chunk.chunk_id
            for context_chunk in context.chunks
        }

        cited_chunk_ids = tuple(
            citation.chunk_id
            for citation in parsed.citations
        )

        unknown_chunk_ids = tuple(
            chunk_id
            for chunk_id in cited_chunk_ids
            if chunk_id not in allowed_chunk_ids
        )

        errors: list[str] = []

        if parsed.malformed_markers:
            errors.append("Malformed citation markers found.")

        if unknown_chunk_ids:
            errors.append("Citation references unknown context chunks.")

        if not cited_chunk_ids:
            errors.append("Answer contains no citation markers.")

        return CitationValidationResult(
            is_valid=not errors,
            cited_chunk_ids=cited_chunk_ids,
            unknown_chunk_ids=unknown_chunk_ids,
            malformed_markers=parsed.malformed_markers,
            errors=tuple(errors),
        )