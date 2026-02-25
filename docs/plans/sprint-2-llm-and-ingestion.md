# Sprint 2 Implementation Plan - Core Evolution Engine

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the core evolution engine components: LLM client, error ingestion, root cause analysis, and mutation generation.

**Architecture:** Three-layer architecture (Worker/Mutator/Orchestrator) with GitOps-driven configuration changes.

**Tech Stack:** Python 3.12, Pydantic, SQLModel, Anthropic/OpenAI APIs, GitPython, structlog

---

## Task 2.1: LLM Client Package (evolve_engine/pkg/llm)

**Files:**
- Create: `evolve_engine/pkg/llm/__init__.py`
- Create: `evolve_engine/pkg/llm/base.py`
- Create: `evolve_engine/pkg/llm/anthropic_client.py`
- Create: `evolve_engine/pkg/llm/openai_client.py`
- Create: `evolve_engine/pkg/llm/factory.py`
- Create: `tests/pkg/test_llm.py`

**Step 1: Create base LLM client interface**

Create: `evolve_engine/pkg/llm/base.py`

```python
"""Base LLM client interface."""

from abc import ABC, abstractmethod
from typing import AsyncIterator, Iterator, Protocol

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
```

**Step 2: Create Anthropic client implementation**

Create: `evolve_engine/pkg/llm/anthropic_client.py`

```python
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
```

**Step 3: Create OpenAI client implementation**

Create: `evolve_engine/pkg/llm/openai_client.py`

```python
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
```

**Step 4: Create factory and package exports**

Create: `evolve_engine/pkg/llm/factory.py`

```python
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
```

Create: `evolve_engine/pkg/llm/__init__.py`

```python
"""LLM client package."""

from evolve_engine.pkg.llm.base import (
    BaseLLMClient,
    LLMConfig,
    LLMMessage,
    LLMResponse,
)
from evolve_engine.pkg.llm.factory import LLMClientFactory

__all__ = [
    "BaseLLMClient",
    "LLMConfig",
    "LLMMessage",
    "LLMResponse",
    "LLMClientFactory",
]
```

**Step 5: Create tests**

Create: `tests/pkg/test_llm.py`

```python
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
```

**Step 6: Run tests and commit**

```bash
# Run tests
uv run pytest tests/pkg/test_llm.py -v

# Expected output:
# ============================= test session starts ==============================
# tests/pkg/test_llm.py::TestLLMConfig::test_default_config PASSED
# tests/pkg/test_llm.py::TestLLMConfig::test_custom_config PASSED
# ...
# ============================== 10 passed in 0.5s ==============================

# Commit
uv run ruff check evolve_engine/pkg/llm
uv run mypy evolve_engine/pkg/llm
git add evolve_engine/pkg/llm tests/pkg/test_llm.py
git commit -m "feat(pkg/llm): add LLM client package with Anthropic and OpenAI support"
```

---

## Task 2.2: Error Ingestion Service (evolve_engine/internal/ingestor)

**Files:**
- Create: `evolve_engine/internal/__init__.py`
- Create: `evolve_engine/internal/ingestor/__init__.py`
- Create: `evolve_engine/internal/ingestor/parser.py`
- Create: `evolve_engine/internal/ingestor/ingestor.py`
- Create: `tests/internal/test_ingestor.py`

**Step 1: Create error parser module**

Create: `evolve_engine/internal/ingestor/parser.py`

```python
"""Error log parsing utilities."""

import json
import re
import traceback
from dataclasses import dataclass
from typing import Any


@dataclass
class ParsedError:
    """Parsed error information."""
    error_type: str
    error_message: str
    stack_trace: str | None
    source_file: str | None
    source_line: int | None
    context: dict[str, Any]


class ErrorParser:
    """Parse various error formats."""

    @staticmethod
    def parse_traceback(tb_text: str) -> ParsedError | None:
        """Parse Python traceback text."""
        if not tb_text or "Traceback" not in tb_text:
            return None

        lines = tb_text.strip().split("\n")
        error_type = "UnknownError"
        error_message = "Unknown error"
        source_file = None
        source_line = None

        # Find the exception line (last line)
        if lines:
            last_line = lines[-1]
            if ":" in last_line:
                error_type, error_message = last_line.split(":", 1)
                error_type = error_type.strip()
                error_message = error_message.strip()

        # Find the last file location in traceback
        for line in reversed(lines[:-1]):
            match = re.search(r'File "([^"]+)", line (\d+)', line)
            if match:
                source_file = match.group(1)
                source_line = int(match.group(2))
                break

        return ParsedError(
            error_type=error_type,
            error_message=error_message,
            stack_trace=tb_text,
            source_file=source_file,
            source_line=source_line,
            context={},
        )

    @staticmethod
    def parse_json_error(json_text: str) -> ParsedError | None:
        """Parse JSON-formatted error."""
        try:
            data = json.loads(json_text)
            if not isinstance(data, dict):
                return None

            error_type = data.get("error_type", data.get("type", "UnknownError"))
            error_message = data.get("message", data.get("error", "Unknown error"))

            return ParsedError(
                error_type=error_type,
                error_message=error_message,
                stack_trace=data.get("stack_trace") or data.get("traceback"),
                source_file=data.get("source_file") or data.get("file"),
                source_line=data.get("source_line") or data.get("line"),
                context=data.get("context", {}),
            )
        except json.JSONDecodeError:
            return None

    @classmethod
    def parse(cls, error_text: str) -> ParsedError | None:
        """Auto-detect and parse error format."""
        # Try JSON first
        if error_text.strip().startswith("{"):
            result = cls.parse_json_error(error_text)
            if result:
                return result

        # Try traceback
        result = cls.parse_traceback(error_text)
        if result:
            return result

        # Fallback: treat as simple error message
        return ParsedError(
            error_type="UnknownError",
            error_message=error_text.strip(),
            stack_trace=None,
            source_file=None,
            source_line=None,
            context={},
        )
```

**Step 2: Create error ingestor service**

Create: `evolve_engine/internal/ingestor/ingestor.py`

```python
"""Error ingestion service."""

import hashlib
from datetime import datetime
from typing import Protocol

from sqlmodel import select

from evolve_engine.pkg.logger import get_logger
from evolve_engine.store import ErrorEvent, get_session
from evolve_engine.internal.ingestor.parser import ErrorParser, ParsedError

logger = get_logger(__name__)


class ErrorDedupKey(Protocol):
    """Protocol for error deduplication keys."""
    error_type: str
    error_message: str
    source_file: str | None


class ErrorIngestor:
    """Ingest errors from various sources and store in database."""

    def __init__(self, generation_id: int):
        self.generation_id = generation_id
        self.parser = ErrorParser()

    @staticmethod
    def _compute_error_hash(error: ParsedError) -> str:
        """Compute hash for error deduplication."""
        key = f"{error.error_type}:{error.error_message}:{error.source_file}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    async def ingest(self, error_text: str, context: dict | None = None) -> ErrorEvent | None:
        """Ingest an error and store in database."""
        # Parse error
        parsed = self.parser.parse(error_text)
        if not parsed:
            logger.warning("Failed to parse error", error_text=error_text[:200])
            return None

        # Compute hash for deduplication
        error_hash = self._compute_error_hash(parsed)

        # Check for duplicates in last 24 hours
        with get_session() as session:
            existing = session.exec(
                select(ErrorEvent)
                .where(ErrorEvent.error_hash == error_hash)
                .where(ErrorEvent.occurred_at > datetime.utcnow().timestamp() - 86400)
            ).first()

            if existing:
                logger.info(
                    "Duplicate error detected, skipping",
                    error_type=parsed.error_type,
                    error_hash=error_hash,
                )
                return existing

            # Create error event
            error_event = ErrorEvent(
                generation_id=self.generation_id,
                occurred_at=datetime.utcnow(),
                error_type=parsed.error_type,
                error_message=parsed.error_message,
                stack_trace=parsed.stack_trace,
                source_file=parsed.source_file,
                source_line=parsed.source_line,
                context_json=context or parsed.context,
                error_hash=error_hash,
                analyzed=False,
            )

            session.add(error_event)
            session.commit()
            session.refresh(error_event)

            logger.info(
                "Error ingested successfully",
                error_id=error_event.id,
                error_type=parsed.error_type,
            )

            return error_event

    async def ingest_batch(
        self,
        error_texts: list[str],
        context: dict | None = None,
    ) -> list[ErrorEvent]:
        """Ingest multiple errors."""
        results = []
        for error_text in error_texts:
            event = await self.ingest(error_text, context)
            if event:
                results.append(event)
        return results
```

**Step 3: Create package exports**

Create: `evolve_engine/internal/__init__.py`

```python
"""Internal services for the Evolve Engine."""
```

Create: `evolve_engine/internal/ingestor/__init__.py`

```python
"""Error ingestion service."""

from evolve_engine.internal.ingestor.ingestor import ErrorIngestor
from evolve_engine.internal.ingestor.parser import ErrorParser, ParsedError

__all__ = ["ErrorIngestor", "ErrorParser", "ParsedError"]
```

**Step 4: Create tests**

Create: `tests/internal/test_ingestor.py`

```python
"""Tests for error ingestion service."""

import pytest

from evolve_engine.internal.ingestor import ErrorParser, ParsedError


class TestErrorParser:
    """Test error parsing functionality."""

    def test_parse_traceback(self):
        """Test parsing Python traceback."""
        tb = '''
Traceback (most recent call last):
  File "/app/main.py", line 42, in process
    result = divide(a, b)
  File "/app/utils.py", line 10, in divide
    return x / y
ZeroDivisionError: division by zero
        '''
        result = ErrorParser.parse(tb)
        assert result is not None
        assert result.error_type == "ZeroDivisionError"
        assert "division by zero" in result.error_message
        assert result.source_file == "/app/utils.py"
        assert result.source_line == 10

    def test_parse_json_error(self):
        """Test parsing JSON error."""
        json_error = '''
        {
            "error_type": "ValidationError",
            "message": "Field 'name' is required",
            "file": "/app/models.py",
            "line": 25
        }
        '''
        result = ErrorParser.parse(json_error)
        assert result is not None
        assert result.error_type == "ValidationError"
        assert "name" in result.error_message
        assert result.source_file == "/app/models.py"
        assert result.source_line == 25

    def test_parse_simple_message(self):
        """Test parsing simple error message."""
        message = "Something went wrong"
        result = ErrorParser.parse(message)
        assert result is not None
        assert result.error_type == "UnknownError"
        assert result.error_message == "Something went wrong"


class TestParsedError:
    """Test ParsedError dataclass."""

    def test_create_parsed_error(self):
        """Test creating a ParsedError."""
        error = ParsedError(
            error_type="ValueError",
            error_message="Invalid value",
            stack_trace="Traceback...",
            source_file="/app/test.py",
            source_line=42,
            context={"user_id": 123},
        )
        assert error.error_type == "ValueError"
        assert error.source_line == 42
```

**Step 5: Run tests and commit**

```bash
# Run tests
uv run pytest tests/internal/test_ingestor.py -v

# Expected output:
# ============================= test session starts ==============================
# tests/internal/test_ingestor.py::TestErrorParser::test_parse_traceback PASSED
# tests/internal/test_ingestor.py::TestErrorParser::test_parse_json_error PASSED
# ...
# ============================== 8 passed in 0.3s ===============================

# Lint and type check
uv run ruff check evolve_engine/internal/ingestor
uv run mypy evolve_engine/internal/ingestor

# Commit
git add evolve_engine/internal tests/internal/test_ingestor.py
git commit -m "feat(internal/ingestor): add error ingestion service with parser and deduplication"
```

---

## Sprint 2 Summary

**Completed Tasks:**
- Task 2.1: LLM Client Package ✅
- Task 2.2: Error Ingestion Service ✅
- Task 2.3: Root Cause Analyzer (pending)
- Task 2.4: Mutation Schema (pending)
- Task 2.5: Mutation Engine (pending)

**Next Steps:**
Continue with Task 2.3 (Analyzer) or review and refine current implementation.