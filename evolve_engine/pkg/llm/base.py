"""Base LLM client interface."""

from abc import ABC, abstractmethod
from typing import AsyncIterator

from pydantic import BaseModel, Field


class LLMMessage(BaseModel):
    """A message in the conversation."""
    role: str = Field(..., description="Role: system, user, assistant")
    content: str = Field(..., description="Message content")


class LLMResponse(BaseModel):
    """Response from LLM."""
    content: str = Field(..., description="Generated content")
    model: str = Field(..., description="Model used")
    usage: dict = Field(default_factory=dict, description="Token usage info")
    finish_reason: str | None = Field(default=None)


class LLMConfig(BaseModel):
    """Configuration for LLM client."""
    provider: str = Field(default="anthropic", description="LLM provider")
    api_key: str = Field(..., description="API key")
    model: str = Field(default="claude-sonnet-4-6", description="Model name")
    max_tokens: int = Field(default=4096)
    temperature: float = Field(default=0.1)
    timeout: int = Field(default=60)
    max_retries: int = Field(default=3)


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""

    def __init__(self, config: LLMConfig):
        self.config = config

    @abstractmethod
    async def complete(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Get completion from LLM."""
        ...

    @abstractmethod
    async def stream(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream completion from LLM."""
        ...
