import logging
import os

from openai import OpenAI

from rag_platform.domain.models import (
    GenerationConfig,
    GenerationPrompt,
    GenerationResult,
)
from rag_platform.generation.errors import GenerationError

logger = logging.getLogger(__name__)


class OpenAIModelClient:
    """OpenAI implementation of the provider-neutral ModelClient contract."""

    PROVIDER_NAME = "openai"

    def __init__(self, client: OpenAI | None = None) -> None:
        if client is not None:
            self._client = client
            return

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise GenerationError(
                "OpenAI API credentials are not configured. "
                "Set the OPENAI_API_KEY environment variable."
            )

        self._client = OpenAI(api_key=api_key)

    def generate(
        self,
        prompt: GenerationPrompt,
        config: GenerationConfig,
    ) -> GenerationResult:
        # GPT-5-family models may reject non-default sampling parameters.
        # Keep the provider adapter responsible for this API-specific detail.
        try:
            if config.model.lower().startswith("gpt-5"):
                response = self._client.responses.create(
                    model=config.model,
                    instructions=prompt.system_instruction,
                    input=prompt.user_prompt,
                    max_output_tokens=config.max_output_tokens,
                )
            else:
                response = self._client.responses.create(
                    model=config.model,
                    instructions=prompt.system_instruction,
                    input=prompt.user_prompt,
                    max_output_tokens=config.max_output_tokens,
                    temperature=config.temperature,
                )
        except Exception as exc:
            logger.exception(
                "OpenAI SDK generation request failed",
                extra={
                    "provider": self.PROVIDER_NAME,
                    "model": config.model,
                },
            )

            # Avoid leaking provider exception details or request data to callers.
            raise GenerationError(
                f"OpenAI generation failed ({type(exc).__name__})."
            ) from exc

        answer = response.output_text

        if not answer or not answer.strip():
            raise GenerationError(
                "OpenAI returned an empty generation response."
            )

        usage = response.usage

        prompt_tokens = usage.input_tokens if usage is not None else None
        completion_tokens = usage.output_tokens if usage is not None else None

        finish_reason = response.status
        
        incomplete_reason = None
        if response.incomplete_details is not None:
            incomplete_reason = response.incomplete_details.reason

        return GenerationResult(
            answer=answer.strip(),
            provider=self.PROVIDER_NAME,
            model=config.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            finish_reason=finish_reason,
        )
