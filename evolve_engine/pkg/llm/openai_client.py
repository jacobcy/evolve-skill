"""OpenAI GPT LLM client implementation."""

from collections.abc import AsyncIterator

import httpx

from evolve_engine.pkg.llm.base import (
    BaseLLMClient,
    LLMConfig,
    LLMMessage,
    LLMResponse,
)


class OpenAIClient(BaseLLMClient):
    """OpenAI GPT API client."""

    API_BASE = "https://api.openai.com/v1"

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.client = httpx.AsyncClient(
            timeout=config.timeout,
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
        )

    async def complete(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Get completion from GPT."""
        api_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        payload = {
            "model": self.config.model,
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "messages": api_messages,
        }

        response = await self.client.post(
            f"{self.API_BASE}/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

        choice = data["choices"][0]
        return LLMResponse(
            content=choice["message"]["content"],
            model=data["model"],
            usage=data.get("usage", {}),
            finish_reason=choice.get("finish_reason"),
        )

    async def stream(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream completion from GPT."""
        yield "Streaming not yet implemented"
