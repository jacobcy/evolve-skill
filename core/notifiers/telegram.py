"""
Telegram notification channel.

Sends notifications via Telegram Bot API.
"""
import logging
from typing import Optional

import httpx

from core.notifiers.base import Notification, BaseNotifier


logger = logging.getLogger(__name__)


class TelegramNotifier(BaseNotifier):
    """
    Sends notifications via Telegram Bot API.

    Features:
    - Markdown formatting support
    - Bot token authentication
    - Channel/group/chat support
    """

    API_BASE_URL = "https://api.telegram.org/bot{token}/sendMessage"

    def __init__(
        self,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None,
        timeout: float = 10.0
    ):
        """
        Initialize Telegram notifier.

        Args:
            bot_token: Telegram bot token (from @BotFather)
            chat_id: Target chat/channel ID
            timeout: Request timeout in seconds
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.timeout = timeout

    def is_enabled(self) -> bool:
        """Check if Telegram is configured."""
        return self.bot_token is not None and self.chat_id is not None

    async def send(self, notification: Notification) -> bool:
        """
        Send notification via Telegram Bot API.

        Args:
            notification: Notification to send

        Returns:
            True if successful, False otherwise
        """
        if not self.is_enabled():
            logger.warning("TelegramNotifier: Not configured, skipping notification")
            return False

        url = self.API_BASE_URL.format(token=self.bot_token)

        # Format message with Markdown
        text = self._format_message(notification)

        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                data = response.json()

                if response.status_code == 200 and data.get("ok"):
                    logger.info(
                        f"TelegramNotifier: Successfully sent notification "
                        f"[{notification.event_type}] to {self.chat_id}"
                    )
                    return True
                else:
                    logger.error(
                        f"TelegramNotifier: Failed to send notification, "
                        f"response: {data}"
                    )
                    return False

        except httpx.TimeoutException:
            logger.error("TelegramNotifier: Timeout sending notification")
            return False
        except Exception as e:
            logger.error(
                f"TelegramNotifier: Error sending notification: {e}",
                exc_info=True
            )
            return False

    def _format_message(self, notification: Notification) -> str:
        """
        Format notification as Markdown message.

        Args:
            notification: Notification to format

        Returns:
            Formatted Markdown string
        """
        # Severity emoji mapping
        emoji_map = {
            "info": "ℹ️",
            "warning": "⚠️",
            "critical": "🚨",
            "success": "✅"
        }

        emoji = emoji_map.get(notification.severity.lower(), "📢")

        # Build message
        lines = [
            f"{emoji} *{self._escape_markdown(notification.title)}*",
            "",
            self._escape_markdown(notification.message),
            "",
            f"_Severity: {notification.severity.upper()}_",
            f"_Event: {notification.event_type}_"
        ]

        # Add data if present
        if notification.data:
            lines.append("")
            lines.append("*Details:*")
            for key, value in notification.data.items():
                lines.append(f"• {key}: `{value}`")

        return "\n".join(lines)

    def _escape_markdown(self, text: str) -> str:
        """
        Escape special Markdown characters.

        Args:
            text: Text to escape

        Returns:
            Escaped text
        """
        # Escape special Markdown characters
        special_chars = [
            '_', '*', '[', ']', '(', ')', '~', '`', '>', '#',
            '+', '-', '=', '|', '{', '}', '.', '!'
        ]
        for char in special_chars:
            text = text.replace(char, f'\\{char}')
        return text
