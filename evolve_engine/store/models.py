"""Database models for the Evolve Engine.

All models use SQLModel for ORM functionality with SQLite backend.
Tables represent the core entities of the evolutionary system:
- Generation: A single generation/instance of the agent
- Evolution: The mutation process that transforms one generation to another
- AssetTransaction: Economic ledger for generation survival
- HealthMetric: Health monitoring data
- ErrorEvent: Error tracking for RCA
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    pass  # Import relationships if needed


class EvolutionTrigger(str, Enum):
    """Enumeration of possible evolution triggers."""

    TIME_THRESHOLD = "time_threshold"
    BANKRUPTCY = "bankruptcy"
    STUCK = "stuck"
    MANUAL = "manual"


class EvolutionStatus(str, Enum):
    """Enumeration of evolution process states."""

    PENDING = "pending"
    ANALYZING = "analyzing"
    MUTATING = "mutating"
    VALIDATING = "validating"
    COMMITTING = "committing"
    COMPLETED = "completed"
    ABORTED = "aborted"
    FAILED = "failed"


class TransactionType(str, Enum):
    """Enumeration of transaction types."""

    INITIAL_GRANT = "initial_grant"
    EARNING = "earning"
    EXPENSE = "expense"
    SURVIVAL_COST = "survival_cost"
    EVOLUTION_COST = "evolution_cost"


class HealthStatus(str, Enum):
    """Enumeration of health states."""

    HEALTHY = "healthy"
    DECLINING = "declining"
    STUCK = "stuck"
    CRITICAL = "critical"


class ErrorSeverity(str, Enum):
    """Enumeration of error severity levels."""

    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    FATAL = "fatal"


# =============================================================================
# Database Models
# =============================================================================


class Generation(SQLModel, table=True):
    """Represents a single generation/instance of the agent.

    Each generation has a unique version number and contains references
    to its parent generation (if any) and the evolution that created it.
    """

    __tablename__ = "generations"

    id: Optional[int] = Field(default=None, primary_key=True)
    version: int = Field(
        index=True,
        description="Monotonically increasing version number",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        index=True,
        description="When this generation was created",
    )
    config_commit_sha: Optional[str] = Field(
        default=None,
        max_length=40,
        description="Git commit SHA of the configuration at creation",
    )

    # Foreign keys
    parent_id: Optional[int] = Field(
        default=None,
        foreign_key="generations.id",
        index=True,
        description="Parent generation ID (null for genesis)",
    )
    evolution_id: Optional[int] = Field(
        default=None,
        foreign_key="evolutions.id",
        description="Evolution that created this generation",
    )

    # Relationships
    parent: Optional["Generation"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "Generation.id"},
    )
    children: List["Generation"] = Relationship(back_populates="parent")
    evolution: Optional["Evolution"] = Relationship(back_populates="target_generation")
    parent_evolution: Optional["Evolution"] = Relationship(
        back_populates="source_generation",
        sa_relationship_kwargs={"foreign_keys": "Evolution.source_generation_id"},
    )
    asset_transactions: List["AssetTransaction"] = Relationship(back_populates="generation")
    health_metrics: List["HealthMetric"] = Relationship(back_populates="generation")
    error_events: List["ErrorEvent"] = Relationship(back_populates="generation")

    class Config:
        table_prefix = ""


class Evolution(SQLModel, table=True):
    """Represents a mutation process that transforms one generation to another.

    Each evolution has a complete lifecycle from PENDING through COMPLETED/FAILED,
    with full traceability of the mutation process including RCA and validation results.
    """

    __tablename__ = "evolutions"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        index=True,
        description="When evolution was initiated",
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last status update timestamp",
    )
    trigger: EvolutionTrigger = Field(
        index=True,
        description="What triggered this evolution",
    )
    trigger_reason: str = Field(
        description="Human-readable reason for trigger",
        sa_column=Column(Text),
    )

    # Status tracking
    status: EvolutionStatus = Field(
        default=EvolutionStatus.PENDING,
        index=True,
        description="Current status in the evolution lifecycle",
    )

    # Error and analysis fields
    error_message: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="High-level error message if failed",
    )
    fatal_error_trace: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="Full stack trace for fatal errors",
    )
    root_cause_analysis: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="AI-generated RCA for the evolution",
    )

    # Mutation payload
    mutation_payload: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="JSON-serialized mutation instructions",
    )

    # Validation results
    validation_errors: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="JSON-serialized validation errors",
    )

    # Git integration
    git_commit_sha: Optional[str] = Field(
        default=None,
        max_length=40,
        description="Git commit SHA of the mutation",
    )
    git_pr_url: Optional[str] = Field(
        default=None,
        description="Pull request URL for the evolution",
    )

    # Foreign keys
    source_generation_id: Optional[int] = Field(
        default=None,
        foreign_key="generations.id",
        index=True,
        description="Source generation (the one being evolved)",
    )
    target_generation_id: Optional[int] = Field(
        default=None,
        foreign_key="generations.id",
        index=True,
        description="Target generation (the result of evolution)",
    )

    # Relationships
    source_generation: Optional["Generation"] = Relationship(
        back_populates="parent_evolution",
        sa_relationship_kwargs={"foreign_keys": "Evolution.source_generation_id"},
    )
    target_generation: Optional["Generation"] = Relationship(
        back_populates="evolution",
        sa_relationship_kwargs={"foreign_keys": "Evolution.target_generation_id"},
    )
    error_events: List["ErrorEvent"] = Relationship(back_populates="evolution")

    class Config:
        table_prefix = ""


class AssetTransaction(SQLModel, table=True):
    """Represents a single economic transaction for a generation.

    Tracks all financial activity including initial grants, earnings,
    expenses, survival costs, and evolution costs.
    """

    __tablename__ = "asset_transactions"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        index=True,
        description="When this transaction occurred",
    )
    amount: float = Field(
        description="Transaction amount (positive for credit, negative for debit)",
    )
    balance_after: float = Field(
        description="Account balance after this transaction",
    )
    transaction_type: TransactionType = Field(
        index=True,
        description="Type of transaction",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Human-readable description of the transaction",
    )

    # Foreign key
    generation_id: int = Field(
        foreign_key="generations.id",
        index=True,
        description="Generation this transaction belongs to",
    )

    # Relationship
    generation: Optional["Generation"] = Relationship(back_populates="asset_transactions")

    class Config:
        table_prefix = ""


class HealthMetric(SQLModel, table=True):
    """Represents a health snapshot for a generation.

    Tracks activity metrics (events processed, tasks completed, errors)
    and calculates an overall health score for the generation.
    """

    __tablename__ = "health_metrics"

    id: Optional[int] = Field(default=None, primary_key=True)
    recorded_at: datetime = Field(
        default_factory=datetime.utcnow,
        index=True,
        description="When this health snapshot was recorded",
    )
    events_processed: int = Field(
        default=0,
        description="Number of events processed since last snapshot",
    )
    tasks_completed: int = Field(
        default=0,
        description="Number of tasks completed since last snapshot",
    )
    errors_encountered: int = Field(
        default=0,
        description="Number of errors encountered since last snapshot",
    )
    health_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Overall health score (0.0 to 1.0)",
    )
    status: HealthStatus = Field(
        default=HealthStatus.HEALTHY,
        index=True,
        description="Current health status",
    )

    # Foreign key
    generation_id: int = Field(
        foreign_key="generations.id",
        index=True,
        description="Generation this health metric belongs to",
    )

    # Relationship
    generation: Optional["Generation"] = Relationship(back_populates="health_metrics")

    class Config:
        table_prefix = ""


class ErrorEvent(SQLModel, table=True):
    """Represents an error event for Root Cause Analysis.

    Captures full error details including stack traces, source location,
    and context for AI-driven root cause analysis.
    """

    __tablename__ = "error_events"

    id: Optional[int] = Field(default=None, primary_key=True)
    occurred_at: datetime = Field(
        default_factory=datetime.utcnow,
        index=True,
        description="When the error occurred",
    )
    error_type: str = Field(
        max_length=255,
        description="Type/class of the error",
    )
    error_message: str = Field(
        sa_column=Column(Text),
        description="Error message (may be truncated for display)",
    )
    stack_trace: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="Full stack trace",
    )
    source_file: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Source file where error occurred",
    )
    source_line: Optional[int] = Field(
        default=None,
        description="Line number in source file",
    )
    context_json: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="JSON-serialized context data",
    )
    severity: ErrorSeverity = Field(
        default=ErrorSeverity.ERROR,
        index=True,
        description="Severity level of the error",
    )
    analyzed: bool = Field(
        default=False,
        index=True,
        description="Whether this error has been analyzed by RCA",
    )

    # Foreign keys
    generation_id: int = Field(
        foreign_key="generations.id",
        index=True,
        description="Generation where error occurred",
    )
    evolution_id: Optional[int] = Field(
        default=None,
        foreign_key="evolutions.id",
        index=True,
        description="Related evolution (if error occurred during evolution)",
    )

    # Relationships
    generation: Optional["Generation"] = Relationship(back_populates="error_events")
    evolution: Optional["Evolution"] = Relationship(back_populates="error_events")

    class Config:
        table_prefix = ""


# Note: Indexes are automatically created by SQLModel via index=True on Field definitions.
# Do NOT add explicit Index() objects here as they would conflict with auto-created indexes.