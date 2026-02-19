"""
Webhook notification channel.

Sends HTTP POST notifications to configured endpoints.
"""
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

import httpx

from core.notifiers.base import Notification, BaseNotifier


logger = logging.getLogger(__name__)


class WebhookNotifier(BaseNotifier):
    """
    Sends notifications via HTTP POST to webhook endpoints.

    Features:
    - Custom headers support (Authorization, etc.)
    - Configurable timeout
    - Graceful error handling
    """

    def __init__(
        self,
        url: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 10.0
    ):
        """
        Initialize webhook notifier.

        Args:
            url: Webhook endpoint URL
            headers: Optional headers to include in requests
            timeout: Request timeout in seconds
        """
        self.url = url
        self.headers = headers or {}
        self.timeout = timeout

    def is_enabled(self) -> bool:
        """Check if webhook is configured."""
        return self.url is not None

    async def send(self, notification: Notification) -> bool:
        """
        Send notification to webhook endpoint.

        Args:
            notification: Notification to send

        Returns:
            True if successful, False otherwise
        """
        if not self.is_enabled():
            logger.warning("WebhookNotifier: Not configured, skipping notification")
            return False

        payload = {
            "event_type": notification.event_type,
            "severity": notification.severity,
            "title": notification.title,
            "message": notification.message,
            "data": notification.data,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.url,
                    json=payload,
                    headers=self.headers
                )

                if 200 <= response.status_code < 300:
                    logger.info(
                        f"WebhookNotifier: Successfully sent notification "
                        f"[{notification.event_type}] to {self.url}"
                    )
                    return True
                else:
                    logger.error(
                        f"WebhookNotifier: Failed to send notification, "
                        f"status {response.status_code}: {response.text}"
                    )
                    return False

        except httpx.TimeoutException:
            logger.error(
                f"WebhookNotifier: Timeout sending notification to {self.url}"
            )
            return False
        except Exception as e:
            logger.error(
                f"WebhookNotifier: Error sending notification: {e}",
                exc_info=True
            )
            return False
