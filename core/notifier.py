"""
Notification dispatcher for evolve_skill.

Routes events to appropriate notification channels with rate limiting.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

from core.events import EventBus, Event
from core.notifiers.base import Notification, BaseNotifier
from core.notifiers.webhook import WebhookNotifier
from core.notifiers.telegram import TelegramNotifier


logger = logging.getLogger(__name__)


# Event types that trigger notifications
NOTIFICATION_EVENTS = [
    "health_stuck",
    "health_declining",
    "balance_low",
    "balance_critical",
    "evolution_triggered",
    "evolution_success",
    "evolution_failed",
    "container_down",
    "idle_too_long"
]

# Events that bypass rate limiting
CRITICAL_EVENTS = [
    "health_stuck",
    "balance_critical",
    "evolution_failed",
    "container_down"
]


class NotificationDispatcher:
    """
    Dispatches notifications based on events.

    Features:
    - Subscribes to EventBus
    - Routes events to multiple notification channels
    - Rate limiting per event type (configurable)
    - Bypass rate limit for critical events
    - Parallel notification sending
    """

    def __init__(
        self,
        event_bus: EventBus,
        config: Dict[str, Any],
        rate_limit_minutes: int = 5
    ):
        """
        Initialize notification dispatcher.

        Args:
            event_bus: Event bus to subscribe to
            config: Notification configuration dictionary
            rate_limit_minutes: Minutes between repeated notifications
        """
        self.event_bus = event_bus
        self.config = config
        self.rate_limit_minutes = rate_limit_minutes
        self.notifiers: List[BaseNotifier] = []
        self.last_notification_time: Dict[str, datetime] = {}

        # Initialize notifiers from config
        self._initialize_notifiers()

    def _initialize_notifiers(self):
        """Initialize notification channels from config."""
        # Webhook notifier
        if "webhook" in self.config:
            webhook_config = self.config["webhook"]
            notifier = WebhookNotifier(
                url=webhook_config.get("url"),
                headers=webhook_config.get("headers"),
                timeout=webhook_config.get("timeout", 10.0)
            )
            if notifier.is_enabled():
                self.notifiers.append(notifier)
                logger.info("NotificationDispatcher: Webhook notifier initialized")

        # Telegram notifier
        if "telegram" in self.config:
            telegram_config = self.config["telegram"]
            notifier = TelegramNotifier(
                bot_token=telegram_config.get("bot_token"),
                chat_id=telegram_config.get("chat_id"),
                timeout=telegram_config.get("timeout", 10.0)
            )
            if notifier.is_enabled():
                self.notifiers.append(notifier)
                logger.info("NotificationDispatcher: Telegram notifier initialized")

        logger.info(
            f"NotificationDispatcher: Initialized {len(self.notifiers)} notifiers"
        )

    async def start(self):
        """Start listening to events."""
        for event_type in NOTIFICATION_EVENTS:
            await self.event_bus.subscribe(event_type, self.handle_event)

        logger.info("NotificationDispatcher: Started and subscribed to events")

    async def stop(self):
        """Stop listening to events."""
        for event_type in NOTIFICATION_EVENTS:
            await self.event_bus.unsubscribe(event_type, self.handle_event)

        logger.info("NotificationDispatcher: Stopped")

    async def handle_event(self, event: Event):
        """
        Handle incoming event and send notifications.

        Args:
            event: Event to process
        """
        logger.info(f"NotificationDispatcher: Handling event '{event.event_type}'")

        # Check rate limiting
        if self._is_rate_limited(event.event_type):
            logger.info(
                f"NotificationDispatcher: Rate limited event '{event.event_type}'"
            )
            return

        # Create notification from event
        notification = self._create_notification(event)

        # Send to all notifiers
        await self._send_to_notifiers(notification)

        # Mark as sent for rate limiting
        self._mark_sent(event.event_type)

    def _create_notification(self, event: Event) -> Notification:
        """
        Create Notification from Event.

        Args:
            event: Event to convert

        Returns:
            Notification object
        """
        data = event.data.copy()

        # Extract notification fields from event data
        severity = data.pop("severity", self._get_default_severity(event.event_type))
        title = data.pop("title", f"Event: {event.event_type}")
        message = data.pop("message", f"Event {event.event_type} occurred")

        return Notification(
            event_type=event.event_type,
            severity=severity,
            title=title,
            message=message,
            data=data
        )

    def _get_default_severity(self, event_type: str) -> str:
        """Get default severity for event type."""
        if event_type in CRITICAL_EVENTS:
            return "critical"
        elif "warning" in event_type or "declining" in event_type or "low" in event_type:
            return "warning"
        elif "success" in event_type:
            return "success"
        return "info"

    def _is_rate_limited(self, event_type: str) -> bool:
        """
        Check if event type is rate limited.

        Critical events bypass rate limiting.

        Args:
            event_type: Event type to check

        Returns:
            True if rate limited, False otherwise
        """
        # Critical events bypass rate limiting
        if event_type in CRITICAL_EVENTS:
            return False

        if event_type not in self.last_notification_time:
            return False

        last_time = self.last_notification_time[event_type]
        elapsed = datetime.now() - last_time

        return elapsed < timedelta(minutes=self.rate_limit_minutes)

    def _mark_sent(self, event_type: str):
        """
        Mark event type as sent for rate limiting.

        Args:
            event_type: Event type to mark
        """
        self.last_notification_time[event_type] = datetime.now()

    async def _send_to_notifiers(self, notification: Notification) -> List[bool]:
        """
        Send notification to all enabled notifiers in parallel.

        Args:
            notification: Notification to send

        Returns:
            List of results (True/False for each notifier)
        """
        if not self.notifiers:
            logger.warning(
                "NotificationDispatcher: No notifiers configured, "
                "skipping notification"
            )
            return []

        # Send to all notifiers in parallel
        tasks = []
        for notifier in self.notifiers:
            if notifier.is_enabled():
                tasks.append(self._send_with_error_handling(notifier, notification))

        results = await asyncio.gather(*tasks, return_exceptions=False)

        success_count = sum(1 for r in results if r)
        logger.info(
            f"NotificationDispatcher: Sent notification to "
            f"{success_count}/{len(results)} notifiers"
        )

        return results

    async def _send_with_error_handling(
        self,
        notifier: BaseNotifier,
        notification: Notification
    ) -> bool:
        """
        Send notification with error handling.

        Args:
            notifier: Notifier to use
            notification: Notification to send

        Returns:
            True if successful, False otherwise
        """
        try:
            return await notifier.send(notification)
        except Exception as e:
            logger.error(
                f"NotificationDispatcher: Error sending notification "
                f"via {notifier.__class__.__name__}: {e}",
                exc_info=True
            )
            return False
