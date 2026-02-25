"""Anthropic Claude LLM client implementation."""

from collections.abc import AsyncIterator

import httpx

from evolve_engine.pkg.llm.base import (
    BaseLLMClient,
    LLMConfig,
    LLMMessage,
    LLMResponse,
)


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude API client."""

    API_BASE = "https://api.anthropic.com/v1"

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.client = httpx.AsyncClient(
            timeout=config.timeout,
            headers={
                "x-api-key": config.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )

    async def complete(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> LLMResponse:
        """Get completion from Claude."""
        # Convert messages to Anthropic format
        system_msg = None
        api_messages = []
        for msg in messages:
            if msg.role == "system":
                system_msg = msg.content
            else:
                api_messages.append({
                    "role": msg.role,
                    "content": msg.content,
                })

        payload = {
            "model": self.config.model,
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "messages": api_messages,
        }
        if system_msg:
            payload["system"] = system_msg

        response = await self.client.post(
            f"{self.API_BASE}/messages",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

        return LLMResponse(
            content=data["content"][0]["text"],
            model=data["model"],
            usage={
                "input_tokens": data.get("usage", {}).get("input_tokens", 0),
                "output_tokens": data.get("usage", {}).get("output_tokens", 0),
            },
            finish_reason=data.get("stop_reason"),
        )

    async def stream(
        self,
        messages: list[LLMMessage],
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream completion from Claude."""
        # Implementation similar to complete but with streaming
        # Yield chunks as they arrive
        yield "Streaming not yet implemented"
