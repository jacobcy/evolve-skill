"""Evolve Engine configuration settings.

Uses pydantic-settings for environment-based configuration with
nested settings separated by double underscore (__).

Example environment variables:
    EVOLVE_DATABASE__URL=sqlite:///custom.db
    EVOLVE_LLM__API_KEY=sk-xxx
    EVOLVE_GIT__BRANCH=develop
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Default paths
DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "evolve_engine.db"
DEFAULT_REPO_PATH = Path(__file__).parent.parent.parent


class DatabaseSettings(BaseSettings):
    """Database configuration for SQLite storage."""

    model_config = SettingsConfigDict(
        env_prefix="EVOLVE_DATABASE__",
        extra="ignore",
    )

    url: str = Field(
        default=f"sqlite:///{DEFAULT_DB_PATH}",
        description="SQLite database URL (sqlite:///path/to/db.db or :memory: for testing)",
    )
    echo: bool = Field(
        default=False,
        description="Echo SQL statements to stdout for debugging",
    )
    pool_size: int = Field(
        default=5,
        description="Connection pool size",
    )
    max_overflow: int = Field(
        default=10,
        description="Maximum number of connections to overflow",
    )
    pool_pre_ping: bool = Field(
        default=True,
        description="Verify connections before using from pool",
    )

    @field_validator("url")
    @classmethod
    def validate_sqlite_url(cls, v: str) -> str:
        """Ensure URL starts with sqlite:/// or sqlite:///:memory:."""
        if v == ":memory:" or v == "sqlite:///:memory:":
            return "sqlite:///:memory:"
        if not v.startswith("sqlite:///"):
            raise ValueError("Only SQLite URLs starting with sqlite:/// are supported")
        return v


class LLMSettings(BaseSettings):
    """LLM provider configuration for Mutator operations."""

    model_config = SettingsConfigDict(
        env_prefix="EVOLVE_LLM__",
        extra="ignore",
    )

    provider: Literal["openai", "anthropic", "local"] = Field(
        default="openai",
        description="LLM provider to use",
    )
    api_key: Optional[SecretStr] = Field(
        default=None,
        description="API key for the LLM provider",
    )
    model: str = Field(
        default="gpt-4o",
        description="Model name to use",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature",
    )
    max_tokens: int = Field(
        default=4096,
        ge=1,
        description="Maximum tokens in response",
    )
    timeout: float = Field(
        default=60.0,
        ge=1.0,
        description="Request timeout in seconds",
    )
    base_url: Optional[str] = Field(
        default=None,
        description="Custom base URL for local/proxy LLMs",
    )


class GitSettings(BaseSettings):
    """Git repository configuration for GitOps workflow."""

    model_config = SettingsConfigDict(
        env_prefix="EVOLVE_GIT__",
        extra="ignore",
    )

    repo_path: Path = Field(
        default=DEFAULT_REPO_PATH,
        description="Path to the Git repository",
    )
    remote_name: str = Field(
        default="origin",
        description="Name of the Git remote",
    )
    base_branch: str = Field(
        default="main",
        description="Base branch for evolution PRs",
    )
    feature_branch_prefix: str = Field(
        default="evolution",
        description="Prefix for evolution feature branches",
    )
    commit_author_name: str = Field(
        default="Evolve Engine",
        description="Git commit author name",
    )
    commit_author_email: str = Field(
        default="evolve@openclaw.local",
        description="Git commit author email",
    )
    create_pr: bool = Field(
        default=True,
        description="Create PR for evolution changes",
    )
    auto_merge: bool = Field(
        default=False,
        description="Auto-merge PRs after validation (dangerous!)",
    )
    gpg_sign: bool = Field(
        default=False,
        description="GPG sign commits",
    )

    @field_validator("repo_path")
    @classmethod
    def validate_repo_path(cls, v: Path) -> Path:
        """Ensure repo_path is a valid Path."""
        return Path(v).expanduser().resolve()


class MutatorSettings(BaseSettings):
    """Mutator layer configuration for evolution intervals and timeouts."""

    model_config = SettingsConfigDict(
        env_prefix="EVOLVE_MUTATOR__",
        extra="ignore",
    )

    # Evolution trigger intervals
    check_interval_seconds: int = Field(
        default=300,
        ge=10,
        description="How often to check evolution triggers (seconds)",
    )
    time_threshold_hours: float = Field(
        default=168.0,  # 7 days
        ge=1.0,
        description="Maximum generation lifetime before forced evolution",
    )
    stuck_threshold_hours: float = Field(
        default=24.0,
        ge=1.0,
        description="Time without activity to consider generation stuck",
    )
    bankruptcy_threshold_hours: float = Field(
        default=24.0,
        ge=1.0,
        description="Time with negative balance to trigger bankruptcy evolution",
    )

    # Validation timeouts
    max_mutation_time_seconds: int = Field(
        default=300,
        ge=10,
        description="Maximum time for mutation generation",
    )
    max_validation_time_seconds: int = Field(
        default=600,
        ge=10,
        description="Maximum time for validation tests",
    )

    # Circuit breaker settings
    max_consecutive_failures: int = Field(
        default=3,
        ge=1,
        description="Maximum consecutive evolution failures before pausing",
    )
    cooldown_minutes_after_failure: int = Field(
        default=30,
        ge=1,
        description="Minutes to wait after max failures before retrying",
    )

    # Health check settings
    health_check_interval_seconds: int = Field(
        default=60,
        ge=10,
        description="Health check interval during evolution",
    )


class Settings(BaseSettings):
    """Main configuration class for the Evolve Engine.

    Combines all nested settings: database, LLM, Git, and mutator.
    Environment variables use double underscore (__) as nested delimiter.

    Example:
        EVOLVE_DATABASE__URL=sqlite:///custom.db
        EVOLVE_LLM__MODEL=gpt-4o-mini
        EVOLVE_GIT__BASE_BRANCH=develop
        EVOLVE_MUTATOR__CHECK_INTERVAL_SECONDS=60
    """

    model_config = SettingsConfigDict(
        env_prefix="EVOLVE_",
        env_nested_delimiter="__",
        extra="ignore",
        validate_default=True,
    )

    app_name: str = Field(
        default="evolve_engine",
        description="Application name",
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode with verbose logging",
    )
    environment: Literal["development", "testing", "production"] = Field(
        default="development",
        description="Runtime environment",
    )

    # Nested settings
    database: DatabaseSettings = Field(
        default_factory=DatabaseSettings,
        description="Database configuration",
    )
    llm: LLMSettings = Field(
        default_factory=LLMSettings,
        description="LLM provider configuration",
    )
    git: GitSettings = Field(
        default_factory=GitSettings,
        description="Git repository configuration",
    )
    mutator: MutatorSettings = Field(
        default_factory=MutatorSettings,
        description="Mutator layer configuration",
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance.

    Settings are cached to avoid re-parsing environment variables
    on every access. The cache can be cleared by calling
    get_settings.cache_clear() if needed.

    Returns:
        Settings: Application settings instance.
    """
    return Settings()
