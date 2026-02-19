"""
Tests for notification system.

Tests all notification channels and dispatcher functionality.
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

from core.events import EventBus, Event
from core.notifiers.base import Notification
from core.notifiers.webhook import WebhookNotifier
from core.notifiers.telegram import TelegramNotifier
from core.notifier import NotificationDispatcher


class TestNotification:
    """Test Notification dataclass."""

    def test_notification_creation(self):
        """Test creating a notification."""
        notif = Notification(
            event_type="container_stuck",
            severity="critical",
            title="Container Stuck",
            message="Container has been stuck for 24 hours",
            data={"container_id": "abc123"}
        )
        assert notif.event_type == "container_stuck"
        assert notif.severity == "critical"
        assert notif.title == "Container Stuck"
        assert notif.message == "Container has been stuck for 24 hours"
        assert notif.data == {"container_id": "abc123"}

    def test_notification_immutability(self):
        """Test that notifications are immutable."""
        notif = Notification(
            event_type="test",
            severity="info",
            title="Test",
            message="Test message",
            data={}
        )
        with pytest.raises(AttributeError):
            notif.severity = "critical"


class TestWebhookNotifier:
    """Test WebhookNotifier."""

    def test_webhook_disabled_without_config(self):
        """Test webhook is disabled when not configured."""
        notifier = WebhookNotifier(url=None)
        assert not notifier.is_enabled()

    def test_webhook_enabled_with_config(self):
        """Test webhook is enabled when configured."""
        notifier = WebhookNotifier(url="https://example.com/webhook")
        assert notifier.is_enabled()

    @pytest.mark.asyncio
    async def test_webhook_send_success(self):
        """Test successful webhook notification."""
        notifier = WebhookNotifier(
            url="https://example.com/webhook",
            headers={"Authorization": "Bearer token123"}
        )

        notif = Notification(
            event_type="test",
            severity="info",
            title="Test",
            message="Test message",
            data={"key": "value"}
        )

        with patch('httpx.AsyncClient') as mock_client:
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_client.return_value = mock_instance

            result = await notifier.send(notif)
            assert result is True

    @pytest.mark.asyncio
    async def test_webhook_send_failure(self):
        """Test webhook handles failures gracefully."""
        notifier = WebhookNotifier(url="https://example.com/webhook")

        notif = Notification(
            event_type="test",
            severity="info",
            title="Test",
            message="Test message",
            data={}
        )

        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.side_effect = Exception("Connection error")
            mock_instance.__aenter__.return_value = mock_instance
            mock_client.return_value = mock_instance

            result = await notifier.send(notif)
            assert result is False


class TestTelegramNotifier:
    """Test TelegramNotifier."""

    def test_telegram_disabled_without_config(self):
        """Test telegram is disabled when not configured."""
        notifier = TelegramNotifier(bot_token=None, chat_id=None)
        assert not notifier.is_enabled()

    def test_telegram_enabled_with_config(self):
        """Test telegram is enabled when configured."""
        notifier = TelegramNotifier(
            bot_token="123456:ABC-DEF",
            chat_id="@test_channel"
        )
        assert notifier.is_enabled()

    @pytest.mark.asyncio
    async def test_telegram_send_success(self):
        """Test successful telegram notification."""
        notifier = TelegramNotifier(
            bot_token="123456:ABC-DEF",
            chat_id="@test_channel"
        )

        notif = Notification(
            event_type="container_stuck",
            severity="critical",
            title="Container Stuck",
            message="Container has been stuck for 24 hours",
            data={"container_id": "abc123"}
        )

        with patch('core.notifiers.telegram.httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"ok": True}
            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_client.return_value = mock_instance

            result = await notifier.send(notif)
            assert result is True


class TestNotificationDispatcher:
    """Test NotificationDispatcher."""

    def test_dispatcher_initialization(self):
        """Test dispatcher initializes correctly."""
        bus = EventBus()
        config = {
            "webhook": {"url": "https://example.com/webhook"},
            "telegram": {
                "bot_token": "123456:ABC-DEF",
                "chat_id": "@test_channel"
            }
        }

        dispatcher = NotificationDispatcher(bus, config)
        assert dispatcher.event_bus == bus
        assert len(dispatcher.notifiers) == 2

    def test_dispatcher_with_no_notifiers(self):
        """Test dispatcher with empty config."""
        bus = EventBus()
        dispatcher = NotificationDispatcher(bus, {})
        assert len(dispatcher.notifiers) == 0

    @pytest.mark.asyncio
    async def test_dispatcher_rate_limiting(self):
        """Test dispatcher rate limits notifications."""
        bus = EventBus()
        config = {
            "webhook": {"url": "https://example.com/webhook"},
        }
        dispatcher = NotificationDispatcher(bus, config, rate_limit_minutes=5)

        # First notification should not be rate limited
        assert not dispatcher._is_rate_limited("health_declining")

        # Mark as sent
        dispatcher._mark_sent("health_declining")

        # Second notification should be rate limited
        assert dispatcher._is_rate_limited("health_declining")

    @pytest.mark.asyncio
    async def test_dispatcher_bypass_rate_limit_for_critical(self):
        """Test dispatcher bypasses rate limit for critical events."""
        bus = EventBus()
        config = {"webhook": {"url": "https://example.com/webhook"}}
        dispatcher = NotificationDispatcher(bus, config, rate_limit_minutes=5)

        # Mark as sent
        dispatcher._mark_sent("health_stuck")

        # Critical events should bypass rate limit
        assert not dispatcher._is_rate_limited("health_stuck")

    @pytest.mark.asyncio
    async def test_dispatcher_creates_notification_from_event(self):
        """Test dispatcher creates notification from event data."""
        bus = EventBus()
        dispatcher = NotificationDispatcher(bus, {})

        event = Event(
            "test_event",
            {
                "severity": "warning",
                "title": "Test Title",
                "message": "Test Message",
                "extra_data": "value"
            }
        )

        notif = dispatcher._create_notification(event)

        assert notif.event_type == "test_event"
        assert notif.severity == "warning"
        assert notif.title == "Test Title"
        assert notif.message == "Test Message"
        assert notif.data == {"extra_data": "value"}

    @pytest.mark.asyncio
    async def test_dispatcher_subscribes_to_events(self):
        """Test dispatcher subscribes to event bus."""
        bus = EventBus()
        config = {"webhook": {"url": "https://example.com/webhook"}}
        dispatcher = NotificationDispatcher(bus, config)

        await dispatcher.start()

        # Should have handlers registered
        assert len(bus._handlers) > 0

        await dispatcher.stop()


class TestIntegration:
    """Integration tests."""

    @pytest.mark.asyncio
    async def test_end_to_end_notification_flow(self):
        """Test complete notification flow from event to webhook."""
        bus = EventBus()
        config = {
            "webhook": {
                "url": "https://example.com/webhook",
                "headers": {"Authorization": "Bearer token"}
            }
        }

        dispatcher = NotificationDispatcher(bus, config)
        await dispatcher.start()

        with patch('httpx.AsyncClient') as mock_client:
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_client.return_value = mock_instance

            # Emit event
            event = Event(
                "health_stuck",
                {
                    "severity": "critical",
                    "title": "Health Stuck",
                    "message": "Container has been stuck for 24 hours",
                    "container_id": "abc123"
                }
            )
            await bus.emit(event)

            # Give time for async processing
            await asyncio.sleep(0.1)

        await dispatcher.stop()
