"""
Test suite for the Event System.

Tests cover:
- Event emission and subscription
- Multiple handlers per event type
- Unsubscribe functionality
- Async handler support
"""
import pytest
import asyncio
from core.events import Event, EventBus


class TestEvent:
    """Test Event dataclass."""

    def test_event_creation(self):
        """Test creating an event with type and data."""
        event = Event(event_type="test_event", data={"key": "value"})
        assert event.event_type == "test_event"
        assert event.data == {"key": "value"}

    def test_event_empty_data(self):
        """Test creating an event with empty data."""
        event = Event(event_type="empty_event", data={})
        assert event.event_type == "empty_event"
        assert event.data == {}


class TestEventBus:
    """Test EventBus async pub/sub system."""

    @pytest.fixture
    def event_bus(self):
        """Create a fresh EventBus for each test."""
        return EventBus()

    @pytest.mark.asyncio
    async def test_subscribe_and_emit_single_handler(self, event_bus):
        """Test subscribing a handler and emitting an event."""
        received_events = []

        def handler(event):
            received_events.append(event)

        # Subscribe handler
        await event_bus.subscribe("test_event", handler)

        # Emit event
        event = Event(event_type="test_event", data={"message": "hello"})
        await event_bus.emit(event)

        # Verify handler was called
        assert len(received_events) == 1
        assert received_events[0].event_type == "test_event"
        assert received_events[0].data == {"message": "hello"}

    @pytest.mark.asyncio
    async def test_multiple_handlers_same_event(self, event_bus):
        """Test multiple handlers subscribed to the same event type."""
        calls = []

        def handler1(event):
            calls.append("handler1")

        def handler2(event):
            calls.append("handler2")

        await event_bus.subscribe("test_event", handler1)
        await event_bus.subscribe("test_event", handler2)

        event = Event(event_type="test_event", data={})
        await event_bus.emit(event)

        # "handler1" and "handler2" are in the order they were subscribed
        assert len(calls) == 2
        assert calls == ["handler1", "handler2"]

    @pytest.mark.asyncio
    async def test_async_handler(self, event_bus):
        """Test that async handlers are properly awaited."""
        executed = []

        async def async_handler(event):
            executed.append("before")
            await asyncio.sleep(0.1)  # Simulate async work
            executed.append("after")

        await event_bus.subscribe("async_event", async_handler)

        event = Event(event_type="async_event", data={})
        await event_bus.emit(event)

        # Verify async handler completed
        assert len(executed) == 2
        assert executed == ["before", "after"]

    @pytest.mark.asyncio
    async def test_mixed_sync_and_async_handlers(self, event_bus):
        """Test that both sync and async handlers work together."""
        execution_order = []

        def sync_handler(event):
            execution_order.append("sync")

        async def async_handler(event):
            execution_order.append("async")
            await asyncio.sleep(0.05)

        await event_bus.subscribe("mixed_event", sync_handler)
        await event_bus.subscribe("mixed_event", async_handler)

        event = Event(event_type="mixed_event", data={})
        await event_bus.emit(event)

        # Handlers execute in subscription order (sync before async)
        assert execution_order == ["sync", "async"]

    @pytest.mark.asyncio
    async def test_unsubscribe(self, event_bus):
        """Test unsubscribing a handler."""
        call_count = {"count": 0}

        def handler(event):
            call_count["count"] += 1

        await event_bus.subscribe("test_event", handler)

        # First emit - handler should be called
        event = Event(event_type="test_event", data={})
        await event_bus.emit(event)
        assert call_count["count"] == 1

        # Unsubscribe
        result = await event_bus.unsubscribe("test_event", handler)
        assert result is True

        # Second emit - handler should NOT be called
        await event_bus.emit(event)
        assert call_count["count"] == 1

    @pytest.mark.asyncio
    async def test_unsubscribe_nonexistent_handler(self, event_bus):
        """Test unsubscribing a handler that was never subscribed."""
        def handler(event):
            pass

        result = await event_bus.unsubscribe("test_event", handler)
        assert result is False

    @pytest.mark.asyncio
    async def test_unsubscribe_nonexistent_event_type(self, event_bus):
        """Test unsubscribing from an event type with no handlers."""
        def handler(event):
            pass

        result = await event_bus.unsubscribe("nonexistent_event", handler)
        assert result is False

    @pytest.mark.asyncio
    async def test_emit_to_unsubscribed_event_type(self, event_bus):
        """Test emitting to an event type with no subscribers."""
        # event_bus starts with no subscribers
        event = Event(event_type="nobody_listening", data={})

        # Should not raise an exception
        await event_bus.emit(event)

    @pytest.mark.asyncio
    async def test_handler_exception_doesnt_stop_others(self, event_bus):
        """Test that one handler exception doesn't prevent other handlers from running."""
        results = []

        def failing_handler(event):
            raise ValueError("Intentional test error")

        def working_handler(event):
            results.append("worked")

        await event_bus.subscribe("test_event", failing_handler)
        await event_bus.subscribe("test_event", working_handler)

        event = Event(event_type="test_event", data={})
        await event_bus.emit(event)

        # Working handler should still have been called
        assert results == ["worked"]
