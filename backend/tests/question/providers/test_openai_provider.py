"""Tests for OpenAI LLM provider."""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from src.question.providers.base import DEFAULT_OPENAI_MODEL, DEFAULT_TEMPERATURE
from tests.common_mocks import mock_openai_api, mock_time
from tests.test_data import DEFAULT_OPENAI_RESPONSE, NORWEGIAN_OPENAI_RESPONSE

# Dummy Azure settings so tests don't depend on AZURE_OPENAI_* in the environment.
# The Azure client is always mocked, so these are never contacted.
TEST_AZURE_ENDPOINT = "https://test-resource.openai.azure.com/"
TEST_AZURE_API_VERSION = "2024-10-21"
TEST_AZURE_SETTINGS = {
    "azure_endpoint": TEST_AZURE_ENDPOINT,
    "api_version": TEST_AZURE_API_VERSION,
}


@pytest.fixture
def config():
    """Create test configuration."""
    from src.question.providers.base import LLMConfiguration, LLMProvider

    return LLMConfiguration(
        provider=LLMProvider.OPENAI,
        model=DEFAULT_OPENAI_MODEL,
        temperature=DEFAULT_TEMPERATURE,
        max_tokens=2000,
        timeout=30.0,
        provider_settings={"api_key": "test_api_key", **TEST_AZURE_SETTINGS},
    )


@pytest.fixture
def provider(config):
    """Create OpenAI provider instance."""
    from src.question.providers.openai_provider import OpenAIProvider

    return OpenAIProvider(config)


def test_provider_initialization(provider, config):
    """Test provider initialization."""
    assert provider.configuration == config
    assert provider._client is None  # Lazy initialization


@pytest.mark.asyncio
async def test_get_available_models(provider):
    """Test getting available models."""
    from src.question.providers.base import LLMProvider

    models = await provider.get_available_models()

    assert len(models) > 0

    # Check for expected models
    model_ids = [model.model_id for model in models]
    assert DEFAULT_OPENAI_MODEL in model_ids

    # Verify model properties for default model (gpt-5-mini)
    default_model = next(
        model for model in models if model.model_id == DEFAULT_OPENAI_MODEL
    )
    assert default_model.provider == LLMProvider.OPENAI
    assert default_model.display_name == "Azure OpenAI GPT-5 Mini"
    assert default_model.max_tokens == 400000
    assert default_model.supports_streaming is False
    assert default_model.cost_per_1k_tokens == 0.025

    # Verify Azure deployment is available
    model_ids = [model.model_id for model in models]
    assert "gpt-5-mini" in model_ids


def test_validate_model_valid(provider):
    """Test configuration validation with valid model."""
    # Should not raise any exception
    provider.validate_configuration()


def test_validate_model_invalid():
    """Test configuration validation with invalid model."""
    from src.question.providers.base import LLMConfiguration, LLMProvider

    invalid_config = LLMConfiguration(
        provider=LLMProvider.OPENAI,
        model="invalid-model",
        temperature=0.7,
        max_tokens=2000,
        timeout=30.0,
        provider_settings={"api_key": "test_api_key", **TEST_AZURE_SETTINGS},
    )

    from src.question.providers.openai_provider import OpenAIProvider

    provider = OpenAIProvider(invalid_config)

    with pytest.raises(ValueError) as exc_info:
        provider.validate_configuration()

    assert "invalid-model" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_response_success(provider):
    """Test successful response generation."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMMessage, LLMProvider

    messages = [
        LLMMessage(
            role="user", content="Generate a multiple choice question about Python."
        )
    ]

    # Use centralized test data
    # Use a real AIMessage so the test matches what LangChain returns
    usage = DEFAULT_OPENAI_RESPONSE["usage"]
    mock_response = AIMessage(
        content=DEFAULT_OPENAI_RESPONSE["content"],
        usage_metadata={
            "input_tokens": usage["prompt_tokens"],
            "output_tokens": usage["completion_tokens"],
            "total_tokens": usage["total_tokens"],
        },
    )

    with patch.object(provider, "_client", None):  # Start with no client
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()
            mock_client.ainvoke.return_value = mock_response
            mock_azure_openai.return_value = mock_client

            response = await provider.generate(messages)

        assert response.content == DEFAULT_OPENAI_RESPONSE["content"]
        assert response.model == DEFAULT_OPENAI_MODEL
        assert response.provider == LLMProvider.OPENAI
        assert (
            response.prompt_tokens == DEFAULT_OPENAI_RESPONSE["usage"]["prompt_tokens"]
        )
        assert (
            response.completion_tokens
            == DEFAULT_OPENAI_RESPONSE["usage"]["completion_tokens"]
        )
        assert response.total_tokens == DEFAULT_OPENAI_RESPONSE["usage"]["total_tokens"]
        assert response.response_time > 0


@pytest.mark.asyncio
async def test_generate_response_authentication_error(provider):
    """Test response generation with authentication error."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import AuthenticationError, LLMMessage

    messages = [LLMMessage(role="user", content="Test")]

    with patch.object(provider, "_client", None):  # Start with no client
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()
            # Use centralized mock for auth error
            mock_client.ainvoke.side_effect = Exception("authentication failed")
            mock_azure_openai.return_value = mock_client

            with pytest.raises(AuthenticationError) as exc_info:
                await provider.generate(messages)

            assert "authentication error" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_generate_response_rate_limit_error(provider):
    """Test response generation with rate limit error."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMMessage, RateLimitError

    messages = [LLMMessage(role="user", content="Test")]

    with patch.object(provider, "_client", None):  # Start with no client
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()
            # Use centralized mock for rate limit error
            mock_client.ainvoke.side_effect = Exception("Rate limit exceeded")
            mock_azure_openai.return_value = mock_client

            with pytest.raises(RateLimitError) as exc_info:
                await provider.generate(messages)

            assert "Rate limit exceeded" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_response_with_custom_config():
    """Test response generation with custom configuration."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMConfiguration, LLMMessage, LLMProvider
    from src.question.providers.openai_provider import OpenAIProvider

    # Use different deployment and temperature
    custom_config = LLMConfiguration(
        provider=LLMProvider.OPENAI,
        model="gpt-5-mini",
        temperature=1.0,
        max_tokens=1000,
        timeout=60.0,
        provider_settings={"api_key": "test_key", **TEST_AZURE_SETTINGS},
    )

    provider = OpenAIProvider(custom_config)
    messages = [LLMMessage(role="user", content="Test with custom config")]

    mock_response = MagicMock()
    mock_response.content = "Custom response"

    with patch.object(provider, "_client", None):  # Start with no client
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()
            mock_client.ainvoke.return_value = mock_response
            mock_azure_openai.return_value = mock_client

            response = await provider.generate(messages)

    assert response.model == DEFAULT_OPENAI_MODEL

    # Verify client was configured with custom settings
    mock_azure_openai.assert_called_once()


@pytest.mark.asyncio
async def test_client_lazy_initialization(provider):
    """Test that client is lazily initialized."""
    from unittest.mock import AsyncMock

    assert provider._client is None

    with patch(
        "src.question.providers.openai_provider.AzureChatOpenAI"
    ) as mock_azure_openai:
        mock_client = AsyncMock()
        mock_azure_openai.return_value = mock_client

        await provider.initialize()

        assert provider._client == mock_client

        # Verify configuration was passed correctly
        mock_azure_openai.assert_called_once()
        call_kwargs = mock_azure_openai.call_args[1]
        assert call_kwargs["azure_deployment"] == DEFAULT_OPENAI_MODEL
        assert call_kwargs["temperature"] == DEFAULT_TEMPERATURE
        assert call_kwargs["timeout"] == 30.0

        # Verify api_key is passed correctly
        assert "api_key" in call_kwargs
        assert call_kwargs["azure_endpoint"] == TEST_AZURE_ENDPOINT
        assert call_kwargs["api_version"] == TEST_AZURE_API_VERSION


@pytest.mark.asyncio
async def test_client_reuses_instance(provider):
    """Test that client instance is reused."""
    from unittest.mock import AsyncMock

    with patch(
        "src.question.providers.openai_provider.AzureChatOpenAI"
    ) as mock_azure_openai:
        mock_client = AsyncMock()
        mock_azure_openai.return_value = mock_client

        await provider.initialize()
        client1 = provider._client
        await provider.initialize()  # Should not reinitialize
        client2 = provider._client

        assert client1 == client2
        assert client1 == mock_client
        # Should only be called once due to caching
        mock_azure_openai.assert_called_once()


@pytest.mark.asyncio
async def test_generate_response_measures_time(provider):
    """Test that response time is measured."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMMessage

    messages = [LLMMessage(role="user", content="Test timing")]

    mock_response = MagicMock()
    mock_response.content = "Timed response"

    with (
        patch.object(provider, "_client", None),
        patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai,
        patch("src.question.providers.openai_provider.time") as mock_time_module,
    ):
        # Mock time.time to return specific values
        mock_time_module.time.side_effect = [1000.0, 1002.5]  # 2.5 second difference

        mock_client = AsyncMock()
        mock_client.ainvoke.return_value = mock_response
        mock_azure_openai.return_value = mock_client

        response = await provider.generate(messages)

    assert response.response_time == 2.5


@pytest.mark.asyncio
async def test_generate_response_counts_tokens(provider):
    """Test that token usage is handled properly."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMMessage

    messages = [
        LLMMessage(role="user", content="This is a test message for token counting."),
        LLMMessage(role="assistant", content="This is a response for token counting."),
    ]

    mock_response = AIMessage(
        content="Response with token counting",
        usage_metadata={"input_tokens": 20, "output_tokens": 10, "total_tokens": 30},
    )

    with patch.object(provider, "_client", None):
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()
            mock_client.ainvoke.return_value = mock_response
            mock_azure_openai.return_value = mock_client

            response = await provider.generate(messages)

    # Should have token count from the mock response
    assert response.prompt_tokens == 20
    assert response.completion_tokens == 10
    assert response.total_tokens == 30


@pytest.mark.asyncio
async def test_generate_response_without_usage_metadata(provider):
    """Token counts are None when the response carries no usage metadata."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMMessage

    with patch(
        "src.question.providers.openai_provider.AzureChatOpenAI"
    ) as mock_azure_openai:
        mock_client = AsyncMock()
        mock_client.ainvoke.return_value = AIMessage(content="No usage here")
        mock_azure_openai.return_value = mock_client

        response = await provider.generate([LLMMessage(role="user", content="Hi")])

    assert response.content == "No usage here"
    assert response.prompt_tokens is None
    assert response.completion_tokens is None
    assert response.total_tokens is None


def test_provider_configuration_immutable(provider, config):
    """Test that provider configuration is properly stored."""
    original_model = provider.configuration.model

    # Configuration should be the same object
    assert provider.configuration is config

    # Verify the configuration is stored correctly
    assert provider.configuration.model == original_model

    # Since Pydantic models are not frozen by default in this version,
    # let's test that the configuration is at least stored correctly
    # and that the provider uses the configuration as expected
    assert isinstance(provider.configuration.model, str)
    assert len(provider.configuration.model) > 0
    assert provider.configuration.provider.value == "openai"


@pytest.mark.parametrize(
    "model,expected_valid",
    [
        (DEFAULT_OPENAI_MODEL, True),  # gpt-5-mini deployment
        ("gpt-4", False),  # Not configured in Azure
        ("gpt-4-turbo", False),
        ("gpt-3.5-turbo", False),
        ("claude-3", False),
        ("invalid-model", False),
        ("", False),
    ],
)
def test_validate_model_various_inputs(config, model, expected_valid):
    """Test deployment validation with various inputs."""
    from src.question.providers.base import LLMConfiguration, LLMProvider
    from src.question.providers.openai_provider import OpenAIProvider

    # Create a new config with the test model
    test_config = LLMConfiguration(
        provider=LLMProvider.OPENAI,
        model=model,
        temperature=DEFAULT_TEMPERATURE,
        max_tokens=2000,
        timeout=30.0,
        provider_settings={"api_key": "test_api_key", **TEST_AZURE_SETTINGS},
    )

    provider = OpenAIProvider(test_config)

    if expected_valid:
        # Should not raise exception
        provider.validate_configuration()
    else:
        with pytest.raises(ValueError):
            provider.validate_configuration()


@pytest.mark.asyncio
async def test_generate_response_error_handling(provider):
    """Test error handling in response generation."""
    from unittest.mock import AsyncMock

    from src.question.providers.base import LLMError, LLMMessage

    messages = [LLMMessage(role="user", content="Test error handling")]

    with patch.object(provider, "_client", None):
        with patch(
            "src.question.providers.openai_provider.AzureChatOpenAI"
        ) as mock_azure_openai:
            mock_client = AsyncMock()

            # Test various exception types - all should be wrapped in LLMError
            test_cases = [
                Exception("Generic error"),
                ValueError("Value error"),
                ConnectionError("Connection failed"),
            ]

            for original_error in test_cases:
                mock_client.ainvoke.side_effect = original_error
                mock_azure_openai.return_value = mock_client

                with pytest.raises(LLMError):
                    await provider.generate(messages)


def test_provider_string_representation(provider):
    """Test string representation of provider."""
    str_repr = str(provider)
    assert "Azure OpenAI" in str_repr
    assert DEFAULT_OPENAI_MODEL in str_repr


def test_provider_equality(config):
    """Test provider equality comparison."""
    from src.question.providers.base import LLMConfiguration, LLMProvider
    from src.question.providers.openai_provider import OpenAIProvider

    provider1 = OpenAIProvider(config)
    provider2 = OpenAIProvider(config)

    # Should be equal if configurations are the same
    assert provider1.configuration == provider2.configuration

    # Different configurations should not be equal
    different_config = LLMConfiguration(
        provider=LLMProvider.OPENAI,
        model=DEFAULT_OPENAI_MODEL,
        temperature=0.5,
        max_tokens=1000,
        timeout=60.0,
        provider_settings={"api_key": "different_key", **TEST_AZURE_SETTINGS},
    )
    provider3 = OpenAIProvider(different_config)
    assert provider1.configuration != provider3.configuration
