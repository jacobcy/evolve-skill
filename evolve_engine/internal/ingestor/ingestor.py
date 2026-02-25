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
    ) -> list:
        """Ingest multiple errors."""
        results = []
        for error_text in error_texts:
            event = await self.ingest(error_text, context)
            if event:
                results.append(event)
        return results
