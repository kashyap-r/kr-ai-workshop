from rag_platform.domain.contracts import ModelClient
from rag_platform.domain.models import (
    ContextPackage,
    GenerationConfig,
    GenerationResult,
)
from rag_platform.generation.prompt_builder import PromptBuilder

"""
AnswerGenerator and QueryService integration
ContextPackage
    ↓
PromptBuilder
    ↓
ModelClient
    ↓
GenerationResult

"""
"""Orchestration for RAG answer generation."""

class AnswerGenerator:
    """Generate answers from assembled RAG context."""

    def __init__(
        self,
        prompt_builder: PromptBuilder,
        model_client: ModelClient,
        config: GenerationConfig,
    ) -> None:
        """Initialize generation dependencies."""
        self._prompt_builder = prompt_builder
        self._model_client = model_client
        self._config = config

    def generate(self, context: ContextPackage) -> GenerationResult:
        """Generate an answer using the supplied context package."""

        prompt = self._prompt_builder.build(context)

        return self._model_client.generate(
            prompt=prompt,
            config=self._config,
        )
