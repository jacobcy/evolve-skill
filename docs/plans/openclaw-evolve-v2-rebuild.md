# OpenClaw Evolve V2 重建执行方案

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 基于 GitOps 驱动的配置修改器架构，重建 OpenClaw Evolve Engine，实现三层解耦（Worker/Mutator/Orchestrator）。

**Architecture:**
- Worker (数据面): OpenClaw Agent 本体，只产生日志和错误，不控制生命周期
- Mutator (控制面): 无状态守护进程，摄取错误→LLM反思→生成配置补丁→提交Git
- Orchestrator (调度面): 外部 CI/CD (GitHub Actions/ArgoCD)，监听Git变更触发部署

**Tech Stack:** Python 3.12+, Pydantic, SQLModel (SQLite), typer, GitPython, httpx

**关键约束红线:**
1. 🚫 绝对禁止 Docker Socket 操作 (只改代码，不动机器)
2. 🚫 必须使用 SQLite + ACID 事务 (禁止裸文件写)
3. 🚫 必须实现三层解耦: Worker/Mutator/Orchestrator
4. 🚫 GitOps 闭环: Mutator 只提交 Git，不执行部署

---

## Sprint 1: 基础设施与数据模型

### Task 1.1: 初始化项目结构

**Files:**
- Create: `pyproject.toml`
- Create: `.python-version`
- Create: `Makefile`

**Step 1: 创建 pyproject.toml**

```toml
[project]
name = "evolve-engine-v2"
version = "2.0.0"
description = "GitOps-Driven Agent Evolution Engine"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.0",
    "sqlmodel>=0.0.16",
    "typer>=0.9",
    "gitpython>=3.1",
    "httpx>=0.27",
    "structlog>=24.1",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
    "mypy>=1.8",
    "ruff>=0.3",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.mypy]
python_version = "3.12"
strict = true

[tool.ruff]
line-length = 100
target-version = "py312"
```

**Step 2: 创建 .python-version**

```
3.12
```

**Step 3: 创建 Makefile**

```makefile
.PHONY: install test lint format check clean run

install:
	uv pip install -e ".[dev]"

test:
	pytest tests/ -v --cov=evolve_engine --cov-report=term-missing

lint:
	ruff check evolve_engine tests
	mypy evolve_engine

format:
	ruff format evolve_engine tests

check: lint test

clean:
	rm -rf .venv __pycache__ .pytest_cache .coverage *.egg-info

run:
	python -m evolve_engine
```

**Step 4: 验证环境**

```bash
uv venv
uv pip install -e ".[dev]"
python -c "import evolve_engine; print('OK')"
```

**Step 5: Commit**

```bash
git add pyproject.toml .python-version Makefile
git commit -m "chore: initialize project structure with uv and pyproject.toml"
```

---

### Task 1.2: 创建 Pydantic Settings 配置模块

**Files:**
- Create: `evolve_engine/__init__.py`
- Create: `evolve_engine/config/__init__.py`
- Create: `evolve_engine/config/settings.py`

**Step 1: 创建 evolve_engine/__init__.py**

```python
"""Evolve Engine V2 - GitOps-Driven Agent Evolution."""

__version__ = "2.0.0"
```

**Step 2: 创建 evolve_engine/config/__init__.py**

```python
"""Configuration management."""

from evolve_engine.config.settings import Settings, get_settings

__all__ = ["Settings", "get_settings"]
```

**Step 3: 创建 evolve_engine/config/settings.py**

```python
"""Pydantic-based application settings.

All configuration is loaded from environment variables or .env file.
No manual .env parsing or json.load() is allowed.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """SQLite database configuration."""

    url: str = Field(default="sqlite:///./evolve.db", description="Database URL")
    echo: bool = Field(default=False, description="Enable SQL echo for debugging")

    @field_validator("url")
    @classmethod
    def validate_sqlite_path(cls, v: str) -> str:
        """Ensure SQLite path is absolute and directory exists."""
        if v.startswith("sqlite:///"):
            path_str = v.replace("sqlite:///", "")
            if not path_str.startswith("/"):
                # Relative path - make it relative to current dir
                path = Path.cwd() / path_str
                path.parent.mkdir(parents=True, exist_ok=True)
                return f"sqlite:///{path}"
            else:
                path = Path(path_str)
                path.parent.mkdir(parents=True, exist_ok=True)
        return v


class LLMSettings(BaseSettings):
    """LLM provider configuration."""

    provider: Literal["openai", "anthropic"] = Field(default="anthropic")
    api_key: str = Field(..., description="API key for LLM provider")
    model: str = Field(default="claude-sonnet-4-6", description="Model name")
    max_tokens: int = Field(default=4096)
    temperature: float = Field(default=0.1)
    timeout: int = Field(default=60, description="Request timeout in seconds")
    max_retries: int = Field(default=3)


class GitSettings(BaseSettings):
    """Git integration configuration."""

    repo_path: Path = Field(default=Path("."), description="Path to git repository")
    remote_name: str = Field(default="origin")
    base_branch: str = Field(default="main")
    commit_author_name: str = Field(default="Evolve Bot")
    commit_author_email: str = Field(default="evolve@openclaw.local")
    create_prs: bool = Field(default=False, description="Create PRs instead of direct commits")
    pr_title_template: str = Field(default="[Evolve] Generation {generation_id} - {trigger_reason}")


class MutatorSettings(BaseSettings):
    """Mutator daemon configuration."""

    ingest_interval_seconds: int = Field(default=60, description="Interval to check for new errors")
    max_error_context: int = Field(default=10, description="Max error events to include in context")
    mutation_timeout_seconds: int = Field(default=120, description="LLM mutation generation timeout")
    require_schema_validation: bool = Field(default=True, description="Require strict schema validation")
    abort_on_validation_failure: bool = Field(default=True, description="Abort evolution if mutation fails validation")


class Settings(BaseSettings):
    """Application settings. All configuration via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",  # Allow extra env vars without error
    )

    # Application
    app_name: str = Field(default="evolve-engine-v2")
    app_version: str = Field(default="2.0.0")
    debug: bool = Field(default=False)

    # Nested settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    git: GitSettings = Field(default_factory=GitSettings)
    mutator: MutatorSettings = Field(default_factory=MutatorSettings)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
```

**Step 4: 创建测试验证配置**

Create: `tests/test_config.py`

```python
"""Tests for configuration management."""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from evolve_engine.config import get_settings, Settings
from evolve_engine.config.settings import DatabaseSettings


class TestDatabaseSettings:
    """Test database configuration validation."""

    def test_default_sqlite_url(self):
        """Test default SQLite URL is relative."""
        settings = DatabaseSettings()
        assert "sqlite:///" in settings.url

    def test_sqlite_path_validation(self):
        """Test SQLite path is validated and directory created."""
        test_path = "/tmp/test_evolve/db.sqlite"
        settings = DatabaseSettings(url=f"sqlite:///{test_path}")
        # Directory should be created
        assert Path("/tmp/test_evolve").exists()


class TestSettings:
    """Test main settings loading."""

    def test_settings_from_env_vars(self, monkeypatch):
        """Test settings loaded from environment variables."""
        monkeypatch.setenv("APP_NAME", "test-app")
        monkeypatch.setenv("DEBUG", "true")
        monkeypatch.setenv("DATABASE__URL", "sqlite:///test.db")

        settings = Settings()
        assert settings.app_name == "test-app"
        assert settings.debug is True
        assert settings.database.url == "sqlite:///test.db"

    def test_nested_settings_with_delimiter(self, monkeypatch):
        """Test nested settings using double underscore delimiter."""
        monkeypatch.setenv("LLM__PROVIDER", "openai")
        monkeypatch.setenv("LLM__API_KEY", "sk-test123")
        monkeypatch.setenv("LLM__MODEL", "gpt-4")

        settings = Settings()
        assert settings.llm.provider == "openai"
        assert settings.llm.api_key == "sk-test123"
        assert settings.llm.model == "gpt-4"


class TestSettingsCache:
    """Test settings caching."""

    def test_get_settings_cached(self, monkeypatch):
        """Test that get_settings returns cached instance."""
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2
```

**Step 5: 验证配置模块**

```bash
# Run tests
pytest tests/test_config.py -v

# Verify type checking
mypy evolve_engine/config --strict

# Verify no regressions
ruff check evolve_engine tests
```

**Step 6: Commit**

```bash
git add evolve_engine/ tests/
git commit -m "feat(config): add Pydantic Settings with nested configuration support"
```

---

### Task 1.3: 创建数据库模型和连接管理

**Files:**
- Create: `evolve_engine/store/__init__.py`
- Create: `evolve_engine/store/database.py`
- Create: `evolve_engine/store/models.py`

**Step 1: 创建模型定义**

```python
"""SQLModel database models for Evolve Engine V2.

All state is persisted via SQLModel/SQLite with ACID guarantees.
No bare file operations (json.dump, open()) are allowed.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel, Relationship


class EvolutionTrigger(str, Enum):
    """Reason for evolution trigger."""
    TIME_THRESHOLD = "time_threshold"  # 7 days uptime
    BANKRUPTCY = "bankruptcy"  # Negative balance for 24h
    STUCK = "stuck"  # No activity for 24h
    MANUAL = "manual"  # --force flag


class EvolutionStatus(str, Enum):
    """Status of an evolution attempt."""
    PENDING = "pending"  # Trigger detected, analysis starting
    ANALYZING = "analyzing"  # LLM root cause analysis in progress
    MUTATING = "mutating"  # Generating configuration patches
    VALIDATING = "validating"  # Schema validation of mutations
    COMMITTING = "committing"  # Git commit/PR creation
    COMPLETED = "completed"  # Successfully committed to Git
    ABORTED = "aborted"  # Validation failed or manual cancellation
    FAILED = "failed"  # Error during process


# ==================== Core State Models ====================

class Generation(SQLModel, table=True):
    """A generation (version) of the Agent.

    Each evolution creates a new generation record.
    """
    __tablename__ = "generations"

    id: int = Field(primary_key=True)
    version: int = Field(index=True, description="Generation number (v1, v2, ...)")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # DNA reference (Git commit SHA of configuration)
    config_commit_sha: Optional[str] = Field(default=None, max_length=40)

    # Parent generation
    parent_id: Optional[int] = Field(default=None, foreign_key="generations.id")

    # Evolution that created this generation
    evolution_id: Optional[int] = Field(default=None, foreign_key="evolutions.id")

    # Relations
    parent: Optional["Generation"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs=dict(remote_side="Generation.id")
    )
    children: list["Generation"] = Relationship(back_populates="parent")
    evolution: Optional["Evolution"] = Relationship(back_populates="target_generation")


class Evolution(SQLModel, table=True):
    """An evolution attempt from one generation to the next.

    Tracks the entire lifecycle: trigger → analysis → mutation → commit.
    """
    __tablename__ = "evolutions"

    id: int = Field(primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Trigger information
    trigger: EvolutionTrigger
    trigger_reason: str = Field(description="Human-readable trigger reason")

    # Status tracking
    status: EvolutionStatus = Field(default=EvolutionStatus.PENDING)
    error_message: Optional[str] = Field(default=None)

    # Root cause analysis (from LLM)
    fatal_error_trace: Optional[str] = Field(default=None)
    root_cause_analysis: Optional[str] = Field(default=None)

    # Mutation result (JSON)
    mutation_payload: Optional[str] = Field(default=None)
    validation_errors: Optional[str] = Field(default=None)

    # Git result
    git_commit_sha: Optional[str] = Field(default=None)
    git_pr_url: Optional[str] = Field(default=None)

    # Relations
    source_generation_id: int = Field(foreign_key="generations.id")
    target_generation_id: Optional[int] = Field(default=None, foreign_key="generations.id")

    source_generation: Generation = Relationship()
    target_generation: Optional[Generation] = Relationship(back_populates="evolution")


class AssetTransaction(SQLModel, table=True):
    """Economic transactions for the Digital Life system.

    All balance changes are recorded as transactions for auditability.
    """
    __tablename__ = "asset_transactions"

    id: int = Field(primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    generation_id: int = Field(foreign_key="generations.id", index=True)

    amount: float = Field(description="Transaction amount (positive for income, negative for cost)")
    balance_after: float = Field(description="Balance after this transaction")

    transaction_type: str = Field(max_length=50)  # "initial_grant", "survival_cost", "earned", etc.
    description: Optional[str] = Field(default=None)


class HealthMetric(SQLModel, table=True):
    """Health monitoring metrics for stuck detection.

    Records activity snapshots for trend analysis.
    """
    __tablename__ = "health_metrics"

    id: int = Field(primary_key=True)
    recorded_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    generation_id: int = Field(foreign_key="generations.id", index=True)

    # Activity metrics
    events_processed: int = Field(default=0)
    tasks_completed: int = Field(default=0)
    errors_encountered: int = Field(default=0)

    # Computed health score (0-100)
    health_score: float = Field(default=100.0)
    status: str = Field(default="healthy")  # healthy, declining, stuck, critical


class ErrorEvent(SQLModel, table=True):
    """Error events captured from Worker for analysis.

    These are the raw inputs to the Analyzer for root cause analysis.
    """
    __tablename__ = "error_events"

    id: int = Field(primary_key=True)
    occurred_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    generation_id: int = Field(foreign_key="generations.id", index=True)

    # Error details
    error_type: str = Field(max_length=100)  # exception class name
    error_message: str = Field()
    stack_trace: Optional[str] = Field(default=None)

    # Context
    source_file: Optional[str] = Field(default=None)
    source_line: Optional[int] = Field(default=None)
    context_json: Optional[str] = Field(default=None)  # Additional context as JSON

    # Processing status
    analyzed: bool = Field(default=False)
    evolution_id: Optional[int] = Field(default=None, foreign_key="evolutions.id")
```

**Step 2: 创建数据库连接管理**

Create: `evolve_engine/store/database.py`

```python
"""Database connection and session management.

Provides SQLModel engine and session factory with proper lifecycle management.
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from evolve_engine.config import get_settings


# Global engine instance (initialized on first use)
_engine: Engine | None = None


def get_engine() -> Engine:
    """Get or create the database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.database.url,
            echo=settings.database.echo,
            # SQLite-specific: enable foreign key support
            connect_args={"check_same_thread": False} if settings.database.url.startswith("sqlite") else {},
        )
    return _engine


def init_database() -> None:
    """Initialize database by creating all tables.

    Safe to call multiple times (tables are created if not exist).
    """
    engine = get_engine()
    # Import all models to ensure they are registered
    from evolve_engine.store import models  # noqa: F401
    SQLModel.metadata.create_all(engine)


def reset_database() -> None:
    """Drop and recreate all tables. WARNING: Destroys all data."""
    engine = get_engine()
    from evolve_engine.store import models  # noqa: F401
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager for database sessions.

    Usage:
        with get_session() as session:
            result = session.exec(select(Model))
    """
    session = Session(get_engine())
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session_dependency() -> Generator[Session, None, None]:
    """FastAPI-style dependency for session management.

    Use with Depends() in FastAPI routes.
    """
    with get_session() as session:
        yield session
```

**Step 3: 创建 store 模块初始化**

Create: `evolve_engine/store/__init__.py`

```python
"""Database storage layer.

Provides SQLModel-based persistence with ACID guarantees.
All state changes go through here - no bare file operations allowed.
"""

from evolve_engine.store.database import (
    get_engine,
    get_session,
    init_database,
    reset_database,
)
from evolve_engine.store.models import (
    AssetTransaction,
    ErrorEvent,
    Evolution,
    EvolutionStatus,
    EvolutionTrigger,
    Generation,
    HealthMetric,
)

__all__ = [
    # Database
    "get_engine",
    "get_session",
    "init_database",
    "reset_database",
    # Models
    "AssetTransaction",
    "ErrorEvent",
    "Evolution",
    "EvolutionStatus",
    "EvolutionTrigger",
    "Generation",
    "HealthMetric",
]
```

**Step 4: 编写并运行测试**

Create: `tests/test_database.py`

```python
"""Tests for database layer."""

import pytest
from sqlmodel import select

from evolve_engine.store import (
    Generation,
    Evolution,
    EvolutionTrigger,
    EvolutionStatus,
    init_database,
    reset_database,
    get_session,
)


class TestDatabaseInitialization:
    """Test database setup and teardown."""

    def test_init_database_creates_tables(self):
        """Test that init_database creates all tables."""
        # Should not raise
        init_database()

        # Verify by creating a record
        with get_session() as session:
            gen = Generation(version=1)
            session.add(gen)
            session.commit()

            # Verify it was created
            result = session.exec(select(Generation)).first()
            assert result is not None
            assert result.version == 1

    def test_reset_database_clears_data(self):
        """Test that reset_database clears all data."""
        init_database()

        # Add some data
        with get_session() as session:
            session.add(Generation(version=1))
            session.commit()

        # Reset
        reset_database()

        # Verify data is gone
        with get_session() as session:
            result = session.exec(select(Generation)).first()
            assert result is None


class TestGenerationModel:
    """Test Generation model operations."""

    @pytest.fixture(autouse=True)
    def setup_db(self):
        """Reset database before each test."""
        reset_database()
        yield

    def test_create_generation(self):
        """Test creating a generation."""
        with get_session() as session:
            gen = Generation(
                version=1,
                config_commit_sha="abc123"
            )
            session.add(gen)
            session.commit()

            # Refresh to get assigned ID
            session.refresh(gen)
            assert gen.id is not None
            assert gen.version == 1

    def test_generation_parent_child_relationship(self):
        """Test parent-child relationships between generations."""
        with get_session() as session:
            # Create parent
            parent = Generation(version=1)
            session.add(parent)
            session.commit()
            session.refresh(parent)

            # Create child
            child = Generation(version=2, parent_id=parent.id)
            session.add(child)
            session.commit()
            session.refresh(child)

            # Verify relationship
            assert child.parent_id == parent.id
            assert child.parent.version == 1


class TestEvolutionModel:
    """Test Evolution model and status tracking."""

    @pytest.fixture(autouse=True)
    def setup_db(self):
        """Reset database before each test."""
        reset_database()
        yield

    def test_create_evolution(self):
        """Test creating an evolution record."""
        with get_session() as session:
            # Create source generation first
            source_gen = Generation(version=1)
            session.add(source_gen)
            session.commit()
            session.refresh(source_gen)

            # Create evolution
            evolution = Evolution(
                trigger=EvolutionTrigger.BANKRUPTCY,
                trigger_reason="Negative balance for 24 hours",
                status=EvolutionStatus.PENDING,
                source_generation_id=source_gen.id,
                fatal_error_trace="RateLimit hit on API X",
                root_cause_analysis="Agent lacks 429 handling"
            )
            session.add(evolution)
            session.commit()
            session.refresh(evolution)

            assert evolution.id is not None
            assert evolution.trigger == EvolutionTrigger.BANKRUPTCY
            assert evolution.status == EvolutionStatus.PENDING

    def test_evolution_status_transitions(self):
        """Test that evolution status can be updated."""
        with get_session() as session:
            # Setup
            gen = Generation(version=1)
            session.add(gen)
            session.commit()
            session.refresh(gen)

            evo = Evolution(
                trigger=EvolutionTrigger.TIME_THRESHOLD,
                trigger_reason="7 days uptime",
                status=EvolutionStatus.PENDING,
                source_generation_id=gen.id
            )
            session.add(evo)
            session.commit()
            session.refresh(evo)

            # Update status
            evo.status = EvolutionStatus.ANALYZING
            session.add(evo)
            session.commit()

            # Verify
            result = session.get(Evolution, evo.id)
            assert result.status == EvolutionStatus.ANALYZING
```

**Step 5: 运行测试验证**

```bash
# 运行所有数据库测试
pytest tests/test_database.py -v

# 验证覆盖率
pytest tests/test_database.py --cov=evolve_engine.store --cov-report=term-missing

# 预期输出: 所有测试通过，覆盖率 >90%
```

**Step 6: Commit**

```bash
git add evolve_engine/store/ tests/test_database.py
git commit -m "feat(store): add SQLModel database models with ACID guarantees"
```

---

### Task 1.4: 创建结构化日志模块

**Files:**
- Create: `evolve_engine/pkg/__init__.py`
- Create: `evolve_engine/pkg/logger/__init__.py`
- Create: `evolve_engine/pkg/logger/structlog_config.py`

**Step 1: 创建 logger 配置**

```python
"""Structured logging configuration using structlog.

All logs are output as JSON for machine parsing and ingestion.
"""

import sys
from typing import Any

import structlog
from structlog.types import EventDict


def add_timestamp(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Add ISO format timestamp to event dict."""
    import datetime
    event_dict["timestamp"] = datetime.datetime.utcnow().isoformat() + "Z"
    return event_dict


def add_log_level(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Add log level to event dict."""
    event_dict["level"] = method_name
    return event_dict


def configure_logging(json_output: bool = True, log_level: str = "INFO") -> None:
    """Configure structlog for structured logging.

    Args:
        json_output: If True, output JSON. If False, output human-readable.
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.ExtraAdder(),
    ]

    if json_output:
        # JSON output for production
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(__import__("logging"), log_level)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)
```

**Step 2: 创建 pkg/__init__.py**

```python
"""Reusable packages without internal dependencies."""
```

**Step 3: 创建 logger/__init__.py**

```python
"""Structured logging utilities."""

from evolve_engine.pkg.logger.structlog_config import (
    configure_logging,
    get_logger,
)

__all__ = ["configure_logging", "get_logger"]
```

**Step 4: Commit**

```bash
git add evolve_engine/pkg/
git commit -m "feat(pkg): add structured logging with structlog"
```

---

## Sprint 1 红线检查清单

在继续 Sprint 2 之前，必须验证以下红线：

- [ ] **🚫 没有裸文件操作**: 搜索 `open(.*, 'w')` 和 `json.dump` 在项目代码中返回 0 结果
- [ ] **✅ 数据库模型已创建**: 运行 `pytest tests/test_database.py` 全部通过
- [ ] **✅ Pydantic Settings 工作**: 可以通过环境变量配置所有设置
- [ ] **✅ 结构化日志配置**: 可以输出 JSON 格式的日志

---

## 下一步

**Sprint 1 完成后，是否需要我继续创建 Sprint 2 (核心引擎反思与突变) 的详细任务？**

Sprint 2 将包含:
- Task 2.1: LLM 客户端封装 (pkg/llm)
- Task 2.2: 错误摄取服务 (internal/ingestor)
- Task 2.3: Analyzer 根因分析引擎 (internal/analyzer)
- Task 2.4: Mutation Schema 定义与验证 (internal/mutator/schema)
- Task 2.5: Mutator 突变引擎 (internal/mutator/engine)