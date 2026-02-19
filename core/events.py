"""
Event System for evolve_skill.

Provides async pub/sub communication between components:
- HealthMonitor
- EconomyEngine
- TriggerMonitor
- NotificationDispatcher

The EventBus supports both synchronous and asynchronous handlers.
"""
import asyncio
import inspect
import logging
from dataclasses import dataclass
from typing import Callable, Dict, List


# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class Event:
    """
    Represents an event with type and associated data.

    Attributes:
        event_type: String identifier for the event type (e.g., "container_stuck")
        data: Dictionary containing event-specific data
    """
    event_type: str
    data: dict


class EventBus:
    """
    Async publish-subscribe event bus.

    Maintains a registry of event types to handlers and supports
    both synchronous and asynchronous event handlers.
    """

    def __init__(self):
        """Initialize the event bus with empty handler registry."""
        self._handlers: Dict[str, List[Callable]] = {}

    async def subscribe(self, event_type: str, handler: Callable) -> None:
        """
        Register a handler for the specified event type.

        Args:
            event_type: The event type to listen for
            handler: Callable that accepts an Event object (sync or async)
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []

        # Avoid duplicate handlers
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)
            logger.debug(f"EventBus: Subscribed handler for '{event_type}'")

    async def unsubscribe(self, event_type: str, handler: Callable) -> bool:
        """
        Remove a handler from the specified event type.

        Args:
            event_type: The event type to remove the handler from
            handler: The handler to remove

        Returns:
            True if handler was removed, False if not found
        """
        if event_type not in self._handlers:
            return False

        try:
            self._handlers[event_type].remove(handler)
            logger.debug(f"EventBus: Unsubscribed handler from '{event_type}'")

            # Clean up empty lists
            if not self._handlers[event_type]:
                del self._handlers[event_type]

            return True
        except ValueError:
            # Handler not in list
            return False

    async def emit(self, event: Event) -> None:
        """
        Emit an event to all subscribed handlers.

        Handles both synchronous and asynchronous handlers.
        Handler exceptions are logged but don't stop other handlers.

        Args:
            event: The Event to emit
        """
        event_type = event.event_type

        if event_type not in self._handlers:
            logger.debug(f"EventBus: No handlers for '{event_type}'")
            return

        handlers = self._handlers[event_type][:]  # Copy to avoid modification during iteration

        for handler in handlers:
            try:
                if inspect.iscoroutinefunction(handler):
                    # Async handler
                    await handler(event)
                else:
                    # Sync handler
                    handler(event)
            except Exception as e:
                logger.error(
                    f"EventBus: Handler error for '{event_type}': {e}",
                    exc_info=True
                )
