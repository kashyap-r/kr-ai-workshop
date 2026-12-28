import os
import logging

from google import genai
from google.genai import types

from rag_platform.domain.models import (
    GenerationConfig,
    GenerationPrompt,
    GenerationResult,
)
from rag_platform.generation.errors import GenerationError
logger = logging.getLogger(__name__)

"""
Gemini adapter
Responsibilities:
- Implement the provider-neutral ModelClient.
- Convert the logical prompt/config into a Gemini request.
- Invoke Gemini.
- Extract generated text and available usage/finish metadata.
- Normalize provider errors into application-level errors.

"""
"""Gemini provider adapter for RAG answer generation."""


class GeminiModelClient:
    """Gemini implementation of the provider-neutral ModelClient contract."""

    PROVIDER_NAME = "gemini"

    def __init__(self, client: genai.Client | None = None) -> None:
        """Initialize the Gemini client.

        An injected client can be used for testing.
        Otherwise, credentials are loaded from environment configuration.
        """
        if client is not None:
            self._client = client
            return

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise GenerationError(
                "Gemini API credentials are not configured. "
                "Set the GEMINI_API_KEY environment variable."
            )

        self._client = genai.Client(api_key=api_key)

    def generate(
        self,
        prompt: GenerationPrompt,
        config: GenerationConfig,
    ) -> GenerationResult:
        """Generate text using Gemini and normalize the response."""

        request_config = types.GenerateContentConfig(
            system_instruction=prompt.system_instruction,
            temperature=config.temperature,
            max_output_tokens=config.max_output_tokens,
        )

        try:
            response = self._client.models.generate_content(
                model=config.model,
                contents=prompt.user_prompt,
                config=request_config,
            )
        except Exception as exc:
            logger.exception("Gemini SDK call failed")

            print(f"Underlying exception type: {type(exc).__name__}")
            print(f"Underlying exception: {exc!r}")

            raise GenerationError(
                f"Gemini generation failed: {type(exc).__name__}: {exc}"
            ) from exc
    
        # except Exception as exc:
        #     raise GenerationError(
        #         "Gemini generation request failed."
        #     ) from exc

        answer = response.text

        if not answer or not answer.strip():
            raise GenerationError(
                "Gemini returned an empty generation response."
            )

        usage = response.usage_metadata

        prompt_tokens = (
            usage.prompt_token_count if usage is not None else None
        )

        completion_tokens = (
            usage.candidates_token_count if usage is not None else None
        )

        finish_reason = None

        if response.candidates:
            reason = response.candidates[0].finish_reason

            if reason is not None:
                finish_reason = getattr(reason, "name", str(reason))

        return GenerationResult(
            answer=answer.strip(),
            provider=self.PROVIDER_NAME,
            model=config.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            finish_reason=finish_reason,
        )
