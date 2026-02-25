"""Store module for the Evolve Engine.

Provides database models and connection utilities.
"""

from evolve_engine.store.database import (
    get_engine,
    get_session,
    get_session_dependency,
    init_database,
    reset_database,
)
from evolve_engine.store.models import (
    AssetTransaction,
    ErrorEvent,
    ErrorSeverity,
    Evolution,
    EvolutionStatus,
    EvolutionTrigger,
    Generation,
    HealthMetric,
    HealthStatus,
    TransactionType,
)

__all__ = [
    # Database utilities
    "get_engine",
    "get_session",
    "get_session_dependency",
    "init_database",
    "reset_database",
    # Models
    "Generation",
    "Evolution",
    "AssetTransaction",
    "HealthMetric",
    "ErrorEvent",
    # Enums
    "EvolutionTrigger",
    "EvolutionStatus",
    "TransactionType",
    "HealthStatus",
    "ErrorSeverity",
]
