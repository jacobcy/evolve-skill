"""
Notification channels for evolve_skill.

Provides modular notification system with:
- BaseNotifier: Abstract interface for all notifiers
- WebhookNotifier: HTTP POST notifications
- TelegramNotifier: Telegram Bot API notifications
"""
from core.notifiers.base import Notification, BaseNotifier
from core.notifiers.webhook import WebhookNotifier
from core.notifiers.telegram import TelegramNotifier

__all__ = [
    "Notification",
    "BaseNotifier",
    "WebhookNotifier",
    "TelegramNotifier",
]
