"""LLM client factory."""

from evolve_engine.pkg.llm.anthropic_client import AnthropicClient
from evolve_engine.pkg.llm.base import BaseLLMClient, LLMConfig
from evolve_engine.pkg.llm.openai_client import OpenAIClient


class LLMClientFactory:
    """Factory for creating LLM clients."""

    _providers: dict[str, type[BaseLLMClient]] = {
        "anthropic": AnthropicClient,
        "openai": OpenAIClient,
    }

    @classmethod
    def create(cls, config: LLMConfig) -> BaseLLMClient:
        """Create an LLM client from config."""
        if config.provider not in cls._providers:
            raise ValueError(
                f"Unknown provider: {config.provider}. "
                f"Available: {list(cls._providers.keys())}"
            )
        client_class = cls._providers[config.provider]
        return client_class(config)

    @classmethod
    def register(cls, provider: str, client_class: type[BaseLLMClient]) -> None:
        """Register a custom LLM client."""
        cls._providers[provider] = client_class
