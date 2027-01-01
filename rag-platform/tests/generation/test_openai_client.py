from typing import cast
from unittest.mock import MagicMock, patch

import pytest
from openai import OpenAI

from rag_platform.domain.models import (
    GenerationConfig,
    GenerationPrompt,
)
from rag_platform.generation.errors import GenerationError
from rag_platform.generation.providers.openai_client import OpenAIModelClient


@pytest.fixture
def mock_openai_client() -> MagicMock:
    return MagicMock()


@pytest.fixture
def model_client(
    mock_openai_client: MagicMock,
) -> OpenAIModelClient:
    return OpenAIModelClient(client=cast(OpenAI, mock_openai_client))


@pytest.fixture
def generation_prompt() -> GenerationPrompt:
    return GenerationPrompt(
        system_instruction="You are a helpful assistant.",
        user_prompt="Explain RAG briefly.",
    )


@pytest.fixture
def generation_config() -> GenerationConfig:
    return GenerationConfig(
        model="gpt-4.1-mini",
        temperature=0.2,
        max_output_tokens=512,
    )


@pytest.fixture
def mock_response() -> MagicMock:
    response = MagicMock()
    response.output_text = "  RAG combines retrieval and generation.  "
    response.status = "completed"
    response.incomplete_details = None

    response.usage = MagicMock()
    response.usage.input_tokens = 100
    response.usage.output_tokens = 25

    return response

def test_successful_generation(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config: GenerationConfig,
    mock_response: MagicMock,
) -> None:
    mock_openai_client.responses.create.return_value = mock_response

    result = model_client.generate(
        generation_prompt,
        generation_config,
    )

    assert result.answer == "RAG combines retrieval and generation."
    assert result.provider == "openai"
    assert result.model == "gpt-4.1-mini"
    assert result.prompt_tokens == 100
    assert result.completion_tokens == 25
    assert result.finish_reason == "completed"


def test_responses_api_receives_expected_arguments(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config: GenerationConfig,
    mock_response: MagicMock,
) -> None:
    mock_openai_client.responses.create.return_value = mock_response

    model_client.generate(
        generation_prompt,
        generation_config,
    )

    mock_openai_client.responses.create.assert_called_once_with(
        model="gpt-4.1-mini",
        instructions="You are a helpful assistant.",
        input="Explain RAG briefly.",
        max_output_tokens=512,
        temperature=0.2,
    )


def test_gpt5_does_not_send_temperature(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    mock_response: MagicMock,
) -> None:
    mock_openai_client.responses.create.return_value = mock_response

    config = GenerationConfig(
        model="gpt-5-mini",
        temperature=0.2,
        max_output_tokens=512,
    )

    model_client.generate(generation_prompt, config)

    mock_openai_client.responses.create.assert_called_once_with(
        model="gpt-5-mini",
        instructions="You are a helpful assistant.",
        input="Explain RAG briefly.",
        max_output_tokens=512,
    )


def test_gpt5_model_matching_is_case_insensitive(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    mock_response: MagicMock,
) -> None:
    mock_openai_client.responses.create.return_value = mock_response

    config = GenerationConfig(
        model="GPT-5-mini",
        temperature=0.2,
        max_output_tokens=512,
    )

    model_client.generate(generation_prompt, config)

    kwargs = mock_openai_client.responses.create.call_args.kwargs
    assert "temperature" not in kwargs


def test_empty_output_raises_generation_error(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config:GenerationConfig,
    mock_response: MagicMock,
) -> None:
    mock_response.output_text = "   "
    mock_openai_client.responses.create.return_value = mock_response

    with pytest.raises(
        GenerationError,
        match="empty generation response",
    ):
        model_client.generate(
            generation_prompt,
            generation_config,
        )


def test_missing_output_text_raises_generation_error(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config: GenerationConfig,
    mock_response: MagicMock,
) -> None:
    mock_response.output_text = None
    mock_openai_client.responses.create.return_value = mock_response

    with pytest.raises(GenerationError):
        model_client.generate(
            generation_prompt,
            generation_config,
        )


def test_provider_exception_is_wrapped_in_generation_error(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config: GenerationConfig,
) -> None:
    mock_openai_client.responses.create.side_effect = RuntimeError(
        "Simulated provider failure"
    )

    with pytest.raises(
        GenerationError,
        match="OpenAI generation failed",
    ):
        model_client.generate(
            generation_prompt,
            generation_config,
        )


def test_missing_usage_returns_none_for_token_counts(
    model_client: OpenAIModelClient,
    mock_openai_client: MagicMock,
    generation_prompt: GenerationPrompt,
    generation_config: GenerationConfig,
    mock_response: MagicMock,
) -> None:
    mock_response.usage = None
    mock_openai_client.responses.create.return_value = mock_response

    result = model_client.generate(
        generation_prompt,
        generation_config,
    )

    assert result.prompt_tokens is None
    assert result.completion_tokens is None


def test_missing_api_key_raises_generation_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with patch(
        "rag_platform.generation.providers.openai_client.OpenAI"
    ) as mock_openai:
        with pytest.raises(
            GenerationError,
            match="OPENAI_API_KEY",
        ):
            OpenAIModelClient()

        mock_openai.assert_not_called()


def test_api_key_initializes_openai_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")

    with patch(
        "rag_platform.generation.providers.openai_client.OpenAI"
    ) as mock_openai:
        OpenAIModelClient()

        mock_openai.assert_called_once_with(
            api_key="test-api-key"
        )
