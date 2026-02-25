"""Database connection and utilities for the Evolve Engine.

Provides SQLAlchemy engine creation, session management, and
convenience functions for database operations.
"""

import contextlib
import logging
from typing import Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel

from evolve_engine.config.settings import get_settings, Settings

logger = logging.getLogger(__name__)

# Global engine instance (initialized lazily)
_engine: Optional[Engine] = None


def get_engine(settings: Optional[Settings] = None) -> Engine:
    """Get or create the SQLAlchemy engine.

    The engine is created lazily and cached. Use this function to get
    a database engine for executing queries.

    Args:
        settings: Optional settings instance. If not provided, will use
            get_settings() to get the default settings.

    Returns:
        Engine: SQLAlchemy engine instance.
    """
    global _engine

    if _engine is None:
        if settings is None:
            settings = get_settings()

        db_settings = settings.database

        engine_kwargs = {
            "url": db_settings.url,
            "echo": db_settings.echo,
            "pool_pre_ping": db_settings.pool_pre_ping,
        }

        # Only add pool settings for non-memory databases
        if db_settings.url != ":memory:" and not db_settings.url.endswith(":memory:"):
            engine_kwargs.update({
                "pool_size": db_settings.pool_size,
                "max_overflow": db_settings.max_overflow,
            })

        _engine = create_engine(**engine_kwargs)

        # Enable foreign key support for SQLite
        if db_settings.url.startswith("sqlite"):
            @event.listens_for(_engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        logger.info(f"Database engine created for: {db_settings.url}")

    return _engine


def init_database(settings: Optional[Settings] = None) -> None:
    """Initialize the database by creating all tables.

    This function creates all tables defined in the models module.
    It is safe to call multiple times - existing tables are not modified.

    Args:
        settings: Optional settings instance for database URL.
    """
    engine = get_engine(settings)
    SQLModel.metadata.create_all(engine)
    logger.info("Database initialized - all tables created")


def reset_database(settings: Optional[Settings] = None) -> None:
    """Reset the database by dropping and recreating all tables.

    WARNING: This function deletes all data in the database.
    Use with caution, primarily in development/testing environments.

    Args:
        settings: Optional settings instance for database URL.
    """
    engine = get_engine(settings)
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    logger.warning("Database reset - all tables dropped and recreated")


@contextlib.contextmanager
def get_session(settings: Optional[Settings] = None) -> Generator[Session, None, None]:
    """Context manager for database sessions.

    Provides a transactional scope around a series of operations.
    Automatically commits on successful exit, rolls back on exception.

    Example:
        with get_session() as session:
            user = session.get(User, 1)
            user.name = "New Name"
            # Automatically committed on exit

    Args:
        settings: Optional settings instance for database URL.

    Yields:
        Session: SQLModel session instance.
    """
    engine = get_engine(settings)
    session = Session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session_dependency() -> Generator[Session, None, None]:
    """FastAPI-style session dependency generator.

    This function is designed for use with FastAPI's dependency injection.
    It yields a session and manages the lifecycle automatically.

    Example FastAPI usage:
        @app.get("/generations")
        def list_generations(session: Session = Depends(get_session_dependency)):
            return session.exec(select(Generation)).all()

    Yields:
        Session: SQLModel session instance.
    """
    with get_session() as session:
        yield session
