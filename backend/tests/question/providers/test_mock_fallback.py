"""Tests for the local-development mock LLM fallback and /utils/llm-status."""

import json
import uuid

import pytest
from fastapi.testclient import TestClient

from src.config import settings
from src.question.providers import (
    LLMConfiguration,
    LLMProvider,
    LLMProviderRegistry,
    MockProvider,
    get_llm_provider_registry,
)
from src.question.templates.manager import get_template_manager
from src.question.types import GenerationParameters, QuestionType
from src.question.types.base import QuestionDifficulty, QuizLanguage
from src.question.types.registry import get_question_type_registry

MODULE_CONTENT = (
    "Cell biology. Mitochondria produce ATP through cellular respiration. "
    "Ribosomes build proteins from amino acids, and the nucleus stores DNA."
)


@pytest.fixture
def registry(monkeypatch: pytest.MonkeyPatch):
    """A fresh registry with no Azure OpenAI key, so only the mock is registered."""
    monkeypatch.setattr(settings, "AZURE_OPENAI_API_KEY", None)
    return LLMProviderRegistry()


@pytest.fixture
def mock_provider() -> MockProvider:
    return MockProvider(
        LLMConfiguration(
            provider=LLMProvider.MOCK,
            model="mock-model",
            provider_settings={"mock_delay": 0},
        )
    )


def test_fallback_active_in_local_without_azure_key(registry, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "local")

    assert registry.is_mock_fallback_active() is True
    assert registry.resolve_generation_provider() == LLMProvider.MOCK


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_no_fallback_outside_local(registry, monkeypatch, environment):
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)

    assert registry.is_mock_fallback_active() is False
    assert registry.resolve_generation_provider() == LLMProvider.OPENAI


def test_no_fallback_when_azure_key_is_set(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "local")
    monkeypatch.setattr(settings, "AZURE_OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(
        settings, "AZURE_OPENAI_ENDPOINT", "https://test-resource.openai.azure.com/"
    )
    registry = LLMProviderRegistry()

    assert registry.is_registered(LLMProvider.OPENAI)
    assert registry.is_mock_fallback_active() is False
    assert registry.resolve_generation_provider() == LLMProvider.OPENAI


@pytest.mark.parametrize("fallback", [True, False])
def test_llm_status_endpoint(client: TestClient, monkeypatch, fallback):
    monkeypatch.setattr(
        get_llm_provider_registry(), "is_mock_fallback_active", lambda: fallback
    )

    response = client.get("/utils/llm-status")

    assert response.status_code == 200
    assert response.json() == {
        "provider": "mock" if fallback else "openai",
        "mock_fallback_active": fallback,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("question_type", list(QuestionType))
@pytest.mark.parametrize("language", [QuizLanguage.ENGLISH, QuizLanguage.NORWEGIAN])
async def test_mock_batch_output_passes_validation(
    mock_provider, question_type, language
):
    """The mock answers real batch prompts with valid questions of the right count."""
    count = 3
    messages = await get_template_manager().create_messages(
        question_type,
        MODULE_CONTENT,
        GenerationParameters(
            target_count=count,
            difficulty=QuestionDifficulty.MEDIUM,
            language=language,
        ),
        language=language,
        extra_variables={
            "module_name": "Cell biology",
            "question_count": count,
            "tone": "academic",
        },
    )

    response = await mock_provider.generate(messages)

    questions = json.loads(response.content)
    assert len(questions) == count
    assert response.metadata["question_type"] == question_type.value

    question_type_impl = get_question_type_registry().get_question_type(question_type)
    for question in questions:
        question_type_impl.validate_data(question)


@pytest.mark.asyncio
@pytest.mark.parametrize("resolved", [LLMProvider.MOCK, LLMProvider.OPENAI])
async def test_batch_regeneration_uses_resolved_provider(monkeypatch, resolved):
    """Single-batch regeneration picks its provider the same way as generation."""
    from unittest.mock import AsyncMock, MagicMock

    from src.question.types import QuestionDifficulty
    from src.quiz.orchestrator.question_generation import (
        orchestrate_single_batch_regeneration,
    )

    class StopAfterProvider(Exception):
        pass

    registry = get_llm_provider_registry()
    get_provider = MagicMock(return_value=MagicMock())
    monkeypatch.setattr(registry, "resolve_generation_provider", lambda: resolved)
    monkeypatch.setattr(registry, "get_provider", get_provider)
    workflow = MagicMock()
    workflow.return_value.process_module = AsyncMock(side_effect=StopAfterProvider)
    monkeypatch.setattr(
        "src.question.workflows.module_batch_workflow.ModuleBatchWorkflow", workflow
    )

    with pytest.raises(StopAfterProvider):
        await orchestrate_single_batch_regeneration(
            quiz_id=uuid.uuid4(),
            module_id="m1",
            module_name="Module",
            module_content=MODULE_CONTENT,
            question_type=QuestionType.MULTIPLE_CHOICE,
            count=2,
            difficulty=QuestionDifficulty.MEDIUM,
            llm_model="mock-model",
            llm_temperature=0.7,
            language=QuizLanguage.ENGLISH,
        )

    get_provider.assert_called_once_with(resolved)
