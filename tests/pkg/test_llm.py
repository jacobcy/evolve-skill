"""Tests for LLM client package."""

import pytest

from evolve_engine.pkg.llm import LLMClientFactory, LLMConfig, LLMMessage
from evolve_engine.pkg.llm.base import LLMResponse


class TestLLMConfig:
    """Test LLM configuration."""

    def test_default_config(self):
        """Test default configuration values."""
        config = LLMConfig(api_key="test-key")
        assert config.provider == "anthropic"
        assert config.model == "claude-sonnet-4-6"
        assert config.max_tokens == 4096
        assert config.temperature == 0.1

    def test_custom_config(self):
        """Test custom configuration."""
        config = LLMConfig(
            provider="openai",
            api_key="sk-test",
            model="gpt-4",
            max_tokens=2048,
            temperature=0.5,
        )
        assert config.provider == "openai"
        assert config.model == "gpt-4"


class TestLLMMessage:
    """Test LLM message model."""

    def test_create_message(self):
        """Test creating a message."""
        msg = LLMMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"


class TestLLMResponse:
    """Test LLM response model."""

    def test_create_response(self):
        """Test creating a response."""
        resp = LLMResponse(
            content="Test response",
            model="claude-3",
            usage={"input_tokens": 10, "output_tokens": 20},
        )
        assert resp.content == "Test response"
        assert resp.model == "claude-3"


class TestLLMClientFactory:
    """Test LLM client factory."""

    def test_create_anthropic_client(self):
        """Test creating Anthropic client."""
        config = LLMConfig(provider="anthropic", api_key="test-key")
        client = LLMClientFactory.create(config)
        assert client.__class__.__name__ == "AnthropicClient"

    def test_create_openai_client(self):
        """Test creating OpenAI client."""
        config = LLMConfig(provider="openai", api_key="sk-test")
        client = LLMClientFactory.create(config)
        assert client.__class__.__name__ == "OpenAIClient"

    def test_unknown_provider_raises(self):
        """Test that unknown provider raises error."""
        config = LLMConfig(provider="unknown", api_key="test")
        with pytest.raises(ValueError, match="Unknown provider"):
            LLMClientFactory.create(config)
