"""Mock LLM provider for testing purposes."""

import asyncio
import json
import re
import time
from typing import Any

from src.config import get_logger

from .base import (
    BaseLLMProvider,
    LLMConfiguration,
    LLMMessage,
    LLMModel,
    LLMProvider,
    LLMResponse,
)

logger = get_logger("mock_provider")


class MockProvider(BaseLLMProvider):
    """Mock LLM provider for testing and development."""

    def __init__(self, configuration: LLMConfiguration):
        super().__init__(configuration)

        # Mock model definitions
        self._models = [
            LLMModel(
                provider=LLMProvider.MOCK,
                model_id="mock-model",
                display_name="Mock Model",
                max_tokens=4096,
                supports_streaming=False,
                cost_per_1k_tokens=0.0,
                description="Mock model for testing",
            ),
            LLMModel(
                provider=LLMProvider.MOCK,
                model_id="mock-large",
                display_name="Mock Large Model",
                max_tokens=8192,
                supports_streaming=False,
                cost_per_1k_tokens=0.0,
                description="Large mock model for testing",
            ),
        ]

        # Mock responses for different question types
        self._mock_responses = {
            "multiple_choice": {
                "question_text": "What is the capital of France?",
                "option_a": "London",
                "option_b": "Berlin",
                "option_c": "Paris",
                "option_d": "Madrid",
                "correct_answer": "C",
            },
            "true_false": {
                "question_text": "The Earth is round.",
                "answer": "true",
                "explanation": "The Earth is approximately spherical in shape.",
            },
            "short_answer": {
                "question_text": "What is the primary function of the heart?",
                "answer": "To pump blood throughout the body",
                "explanation": "The heart is a muscular organ that pumps blood through the circulatory system.",
            },
        }

    @property
    def provider_name(self) -> LLMProvider:
        """Return the provider name."""
        return LLMProvider.MOCK

    async def initialize(self) -> None:
        """Initialize the mock provider (no-op)."""
        logger.info("mock_provider_initialized")

    async def generate(self, messages: list[LLMMessage], **kwargs: Any) -> LLMResponse:
        """
        Generate a mock response.

        Args:
            messages: List of messages for the conversation
            **kwargs: Additional generation parameters

        Returns:
            Mock LLM response
        """
        start_time = time.time()

        # Simulate API delay
        delay = self.configuration.provider_settings.get("mock_delay", 0.1)
        await asyncio.sleep(delay)

        batch_type = self._detect_batch_question_type(messages)
        if batch_type:
            # Batch generation prompt: return a JSON array of valid questions
            question_type = batch_type
            count = self._detect_question_count(messages)
            content = json.dumps(
                [
                    self._build_batch_question(batch_type, i)
                    for i in range(1, count + 1)
                ],
                indent=2,
                ensure_ascii=False,
            )
        else:
            # Determine question type from messages
            question_type = self._detect_question_type(messages)

            # Generate appropriate mock response
            if question_type in self._mock_responses:
                mock_data = self._mock_responses[question_type].copy()
            else:
                mock_data = self._mock_responses["multiple_choice"].copy()

            # Convert to JSON string as LLMs would return
            content = json.dumps(mock_data, indent=2)

        response_time = time.time() - start_time

        # Simulate token usage
        prompt_tokens = sum(len(msg.content.split()) for msg in messages)
        completion_tokens = len(content.split())
        total_tokens = prompt_tokens + completion_tokens

        logger.info(
            "mock_generation_completed",
            model=self.configuration.model,
            question_type=question_type,
            response_time=response_time,
            content_length=len(content),
        )

        return LLMResponse(
            content=content,
            model=self.configuration.model,
            provider=self.provider_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            response_time=response_time,
            metadata={"mock_response": True, "question_type": question_type, **kwargs},
        )

    async def get_available_models(self) -> list[LLMModel]:
        """
        Get list of available mock models.

        Returns:
            List of mock models
        """
        return self._models.copy()

    def validate_configuration(self) -> None:
        """
        Validate the mock provider configuration.

        Raises:
            ValueError: If configuration is invalid
        """
        if self.configuration.provider != LLMProvider.MOCK:
            raise ValueError(f"Configuration provider must be {LLMProvider.MOCK}")

        # Validate model is supported
        available_model_ids = [model.model_id for model in self._models]
        if self.configuration.model not in available_model_ids:
            raise ValueError(
                f"Model {self.configuration.model} is not supported. "
                f"Available models: {', '.join(available_model_ids)}"
            )

    def _detect_question_type(self, messages: list[LLMMessage]) -> str:
        """
        Detect question type from messages.

        Args:
            messages: List of messages

        Returns:
            Detected question type
        """
        # Simple detection based on keywords in messages
        content = " ".join(msg.content.lower() for msg in messages)

        if "true" in content and "false" in content:
            return "true_false"
        elif "short answer" in content or "explain" in content:
            return "short_answer"
        else:
            return "multiple_choice"

    # JSON keys that only appear in one batch template, checked in order.
    # multiple_answer must precede multiple_choice (both mention "option_a").
    _BATCH_TYPE_MARKERS: tuple[tuple[str, str], ...] = (
        ('"categories"', "categorization"),
        ('"pairs"', "matching"),
        ('"blanks"', "fill_in_blank"),
        ('"correct_answers"', "multiple_answer"),
        ('"option_a"', "multiple_choice"),
    )

    # Batch templates ask for "exactly N" (English) or "nøyaktig N" (Norwegian)
    _COUNT_PATTERN = re.compile(r"(?:exactly|nøyaktig)\s+(\d+)", re.IGNORECASE)

    def _detect_batch_question_type(self, messages: list[LLMMessage]) -> str | None:
        """
        Detect the question type of a batch generation prompt.

        Batch templates ask for "exactly N" questions ("nøyaktig N" in
        Norwegian) and describe the JSON format of their question type.

        Returns:
            The question type value, or None if this is not a batch prompt
        """
        content = " ".join(msg.content for msg in messages)
        if not self._COUNT_PATTERN.search(content):
            return None

        for marker, question_type in self._BATCH_TYPE_MARKERS:
            if marker in content:
                return question_type

        lowered = content.lower()
        if "true/false" in lowered or "sant/usant" in lowered:
            return "true_false"

        return None

    def _detect_question_count(self, messages: list[LLMMessage]) -> int:
        """Get the number of questions a batch prompt asks for (1-50)."""
        # The count is in the user prompt; system prompts may say e.g.
        # "exactly 5 options", so only fall back to them if needed.
        user_content = " ".join(m.content for m in messages if m.role == "user")
        content = user_content or " ".join(msg.content for msg in messages)
        match = self._COUNT_PATTERN.search(content)
        count = int(match.group(1)) if match else 1
        return max(1, min(count, 50))

    def _build_batch_question(self, question_type: str, index: int) -> dict[str, Any]:
        """
        Build one placeholder question that passes validation for its type.

        Args:
            question_type: The question type value
            index: 1-based position of the question in the batch

        Returns:
            Question data in the format the batch templates ask for
        """
        prefix = f"[MOCK] Placeholder question {index}"
        explanation = (
            "Generated by the mock LLM provider because Azure OpenAI is not "
            "configured. Not based on module content."
        )

        if question_type == "multiple_answer":
            return {
                "question_text": f"{prefix}: which options are correct?",
                "option_a": "Correct option A",
                "option_b": "Incorrect option B",
                "option_c": "Correct option C",
                "option_d": "Incorrect option D",
                "option_e": "Incorrect option E",
                "correct_answers": ["A", "C"],
                "explanation": explanation,
            }
        if question_type == "true_false":
            return {
                "question_text": f"{prefix}: this statement is true.",
                "correct_answer": index % 2 == 1,
                "explanation": explanation,
            }
        if question_type == "fill_in_blank":
            return {
                "question_text": f"{prefix}: the answer is [blank_1].",
                "blanks": [
                    {
                        "position": 1,
                        "correct_answer": "mock",
                        "answer_variations": ["Mock"],
                    }
                ],
                "explanation": explanation,
            }
        if question_type == "matching":
            return {
                "question_text": f"{prefix}: match each term to its definition.",
                "pairs": [
                    {"question": f"Term {n}", "answer": f"Definition {n}"}
                    for n in range(1, 4)
                ],
                "distractors": ["Unrelated definition"],
                "explanation": explanation,
            }
        if question_type == "categorization":
            return {
                "question_text": f"{prefix}: sort the items into categories.",
                "categories": [
                    {"name": "Category A", "correct_items": ["item_1", "item_2"]},
                    {"name": "Category B", "correct_items": ["item_3", "item_4"]},
                ],
                "items": [
                    {"id": f"item_{n}", "text": f"Item {n}"} for n in range(1, 5)
                ],
                "distractors": [{"id": "item_x", "text": "Unrelated item"}],
                "explanation": explanation,
            }

        # multiple_choice (default)
        return {
            "question_text": f"{prefix}: which option is correct?",
            "option_a": "Incorrect option A",
            "option_b": "Incorrect option B",
            "option_c": "Correct option C",
            "option_d": "Incorrect option D",
            "correct_answer": "C",
            "explanation": explanation,
        }

    def set_mock_response(self, question_type: str, response: dict[str, Any]) -> None:
        """
        Set a custom mock response for a question type.

        Args:
            question_type: The question type
            response: The mock response data
        """
        self._mock_responses[question_type] = response.copy()

        logger.info(
            "mock_response_updated",
            question_type=question_type,
            response_keys=list(response.keys()),
        )

    def should_fail(self, failure_mode: str = "general") -> None:
        """
        Configure the mock provider to fail on next request.

        Args:
            failure_mode: Type of failure to simulate
        """
        # Store failure mode in provider settings
        self.configuration.provider_settings["mock_failure_mode"] = failure_mode

        logger.info("mock_provider_configured_to_fail", failure_mode=failure_mode)
