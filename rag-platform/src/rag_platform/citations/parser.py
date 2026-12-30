import re

from rag_platform.citations.models import (
    CitationParseResult,
    ParsedCitation,
)


class CitationParser:
    """Extract inline citation markers from generated answer text."""

    MARKER_PATTERN = re.compile(
        r"\[CIT:([A-Za-z0-9_-]+)\]"
    )

    CITATION_PREFIX_PATTERN = re.compile(
        r"\[CIT(?::|\s)",
        re.IGNORECASE,
    )

    def parse(self, answer: str) -> CitationParseResult:
        citations: list[ParsedCitation] = []
        malformed: list[str] = []

        for match in self.CITATION_PREFIX_PATTERN.finditer(answer):
            marker_start = match.start()
            marker_end = answer.find("]", marker_start)

            if marker_end == -1:
                malformed.append(answer[marker_start:])
                continue

            marker = answer[marker_start : marker_end + 1]

            if not self.MARKER_PATTERN.fullmatch(marker):
                malformed.append(marker)

        for match in self.MARKER_PATTERN.finditer(answer):
            citations.append(
                ParsedCitation(chunk_id=match.group(1))
            )

        return CitationParseResult(
            citations=tuple(citations),
            malformed_markers=tuple(malformed),
        )
