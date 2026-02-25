"""Tests for the database module."""

import pytest
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel, select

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


class TestDatabaseInitialization:
    """Tests for database initialization."""

    def test_init_database_creates_tables(self):
        """Test that init_database creates all expected tables."""
        # Use in-memory database for tests
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        engine = get_engine(settings)
        init_database(settings)

        # Verify tables were created
        inspector = inspect(engine)
        tables = inspector.get_table_names()

        expected_tables = [
            "generations",
            "evolutions",
            "asset_transactions",
            "health_metrics",
            "error_events",
        ]

        for table in expected_tables:
            assert table in tables, f"Table {table} should exist"

    def test_reset_database(self):
        """Test that reset_database clears all data."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        # Add a generation
        with get_session(settings) as session:
            gen = Generation(version=1)
            session.add(gen)
            session.commit()

        # Verify it exists
        with get_session(settings) as session:
            result = session.exec(select(Generation)).first()
            assert result is not None

        # Reset database
        reset_database(settings)

        # Verify it's gone
        with get_session(settings) as session:
            result = session.exec(select(Generation)).first()
            assert result is None


class TestGenerationModel:
    """Tests for the Generation model."""

    def test_create_generation(self):
        """Test creating a generation."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            gen = Generation(
                version=1,
                config_commit_sha="abc123",
            )
            session.add(gen)
            session.commit()

            # Verify it was created
            result = session.exec(select(Generation)).first()
            assert result is not None
            assert result.version == 1
            assert result.config_commit_sha == "abc123"

    def test_generation_parent_child_relationship(self):
        """Test parent-child relationships between generations."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            # Create parent generation
            parent = Generation(version=1)
            session.add(parent)
            session.commit()
            session.refresh(parent)

            # Create child generation
            child = Generation(version=2, parent_id=parent.id)
            session.add(child)
            session.commit()
            session.refresh(child)

            # Verify relationships
            assert child.parent_id == parent.id
            assert child.parent is not None
            assert child.parent.version == 1


class TestEvolutionModel:
    """Tests for the Evolution model."""

    def test_create_evolution(self):
        """Test creating an evolution."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            evolution = Evolution(
                trigger=EvolutionTrigger.TIME_THRESHOLD,
                trigger_reason="Generation exceeded 7 days",
                status=EvolutionStatus.PENDING,
            )
            session.add(evolution)
            session.commit()

            # Verify it was created
            result = session.exec(select(Evolution)).first()
            assert result is not None
            assert result.trigger == EvolutionTrigger.TIME_THRESHOLD
            assert result.status == EvolutionStatus.PENDING

    def test_evolution_status_enum(self):
        """Test evolution status enum values."""
        statuses = [
            EvolutionStatus.PENDING,
            EvolutionStatus.ANALYZING,
            EvolutionStatus.MUTATING,
            EvolutionStatus.VALIDATING,
            EvolutionStatus.COMMITTING,
            EvolutionStatus.COMPLETED,
            EvolutionStatus.ABORTED,
            EvolutionStatus.FAILED,
        ]
        for status in statuses:
            assert isinstance(status, EvolutionStatus)


class TestAssetTransactionModel:
    """Tests for the AssetTransaction model."""

    def test_create_transaction(self):
        """Test creating an asset transaction."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            # Create a generation first
            gen = Generation(version=1)
            session.add(gen)
            session.commit()
            session.refresh(gen)

            # Create transaction
            tx = AssetTransaction(
                generation_id=gen.id,
                amount=100.0,
                balance_after=100.0,
                transaction_type=TransactionType.INITIAL_GRANT,
                description="Initial grant",
            )
            session.add(tx)
            session.commit()

            # Verify it was created
            result = session.exec(select(AssetTransaction)).first()
            assert result is not None
            assert result.amount == 100.0
            assert result.transaction_type == TransactionType.INITIAL_GRANT


class TestHealthMetricModel:
    """Tests for the HealthMetric model."""

    def test_create_health_metric(self):
        """Test creating a health metric."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            # Create a generation first
            gen = Generation(version=1)
            session.add(gen)
            session.commit()
            session.refresh(gen)

            # Create health metric
            metric = HealthMetric(
                generation_id=gen.id,
                events_processed=100,
                tasks_completed=50,
                errors_encountered=2,
                health_score=0.98,
                status=HealthStatus.HEALTHY,
            )
            session.add(metric)
            session.commit()

            # Verify it was created
            result = session.exec(select(HealthMetric)).first()
            assert result is not None
            assert result.health_score == 0.98
            assert result.status == HealthStatus.HEALTHY


class TestErrorEventModel:
    """Tests for the ErrorEvent model."""

    def test_create_error_event(self):
        """Test creating an error event."""
        from evolve_engine.config.settings import Settings, DatabaseSettings

        settings = Settings(
            database=DatabaseSettings(url=":memory:")
        )

        init_database(settings)

        with get_session(settings) as session:
            # Create a generation first
            gen = Generation(version=1)
            session.add(gen)
            session.commit()
            session.refresh(gen)

            # Create error event
            error = ErrorEvent(
                generation_id=gen.id,
                error_type="ValueError",
                error_message="Something went wrong",
                stack_trace="Traceback (most recent call last): ...",
                source_file="/path/to/file.py",
                source_line=42,
                severity=ErrorSeverity.ERROR,
            )
            session.add(error)
            session.commit()

            # Verify it was created
            result = session.exec(select(ErrorEvent)).first()
            assert result is not None
            assert result.error_type == "ValueError"
            assert result.analyzed is False
