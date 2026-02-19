"""
Base notification interface.

Defines the contract for all notification channels.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any


@dataclass(frozen=True)
class Notification:
    """
    Immutable notification data.

    Attributes:
        event_type: Event type identifier
        severity: Severity level (info, warning, critical, success)
        title: Notification title
        message: Detailed message
        data: Additional event data
    """
    event_type: str
    severity: str
    title: str
    message: str
    data: Dict[str, Any]


class BaseNotifier(ABC):
    """
    Abstract base class for notification channels.

    All notifiers must implement send() and is_enabled() methods.
    """

    @abstractmethod
    async def send(self, notification: Notification) -> bool:
        """
        Send notification through this channel.

        Args:
            notification: The notification to send

        Returns:
            True if sent successfully, False otherwise
        """
        pass

    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Check if this notifier is configured and enabled.

        Returns:
            True if notifier is ready to send notifications
        """
        pass
