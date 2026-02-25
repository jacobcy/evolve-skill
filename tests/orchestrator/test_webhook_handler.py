"""Tests for webhook handler."""

import pytest
import hmac
import hashlib
import json

from evolve_engine.orchestrator.webhook_handler import (
    WebhookHandler,
    WebhookEvent,
)


class TestWebhookEvent:
    """Test WebhookEvent model."""

    def test_creation(self):
        """Test event creation."""
        event = WebhookEvent(
            event_type="push",
            action=None,
            payload={"ref": "refs/heads/main"},
        )
        assert event.event_type == "push"
        assert event.action is None

    def test_creation_with_action(self):
        """Test event creation with action."""
        event = WebhookEvent(
            event_type="pull_request",
            action="opened",
            payload={"pull_request": {"number": 1}},
        )
        assert event.event_type == "pull_request"
        assert event.action == "opened"


class TestWebhookHandler:
    """Test Webhook handler."""

    @pytest.fixture
    def handler(self):
        """Create webhook handler."""
        return WebhookHandler(secret="test-secret")

    @pytest.fixture
    def handler_no_secret(self):
        """Create webhook handler without secret."""
        return WebhookHandler(secret=None)

    def test_init(self):
        """Test handler initialization."""
        handler = WebhookHandler(secret="test-secret")
        assert handler.secret == "test-secret"

    def test_init_no_secret(self):
        """Test handler initialization without secret."""
        handler = WebhookHandler()
        assert handler.secret is None

    def test_verify_signature_valid(self, handler):
        """Test signature verification with valid signature."""
        payload = b'{"test": "data"}'
        signature = hmac.new(
            b"test-secret",
            payload,
            hashlib.sha256
        ).hexdigest()

        result = handler.verify_signature(payload, f"sha256={signature}")
        assert result is True

    def test_verify_signature_invalid(self, handler):
        """Test signature verification with invalid signature."""
        payload = b'{"test": "data"}'
        result = handler.verify_signature(payload, "sha256=invalid")
        assert result is False

    def test_verify_signature_no_secret(self, handler_no_secret):
        """Test signature verification when no secret configured."""
        payload = b'{"test": "data"}'
        result = handler_no_secret.verify_signature(payload, "any-signature")
        assert result is True  # Should skip verification

    def test_parse_event(self, handler):
        """Test parsing webhook event."""
        event = handler.parse_event("push", {"ref": "refs/heads/main"})
        assert event.event_type == "push"
        assert event.payload == {"ref": "refs/heads/main"}

    def test_parse_event_with_action(self, handler):
        """Test parsing webhook event with action."""
        event = handler.parse_event("pull_request", {"action": "opened", "number": 1})
        assert event.event_type == "pull_request"
        assert event.action == "opened"

    def test_handle_push(self, handler):
        """Test handling push events."""
        event = WebhookEvent(
            event_type="push",
            action=None,
            payload={
                "ref": "refs/heads/main",
                "commits": [{"message": "Test commit"}],
                "head_commit": {"message": "Head commit"},
            },
        )

        result = handler.handle_push(event)

        assert result["event"] == "push"
        assert result["branch"] == "main"
        assert len(result["commits"]) == 1

    def test_handle_push_simple_ref(self, handler):
        """Test handling push with simple ref."""
        event = WebhookEvent(
            event_type="push",
            action=None,
            payload={"ref": "main"},
        )

        result = handler.handle_push(event)
        assert result["branch"] == "main"

    def test_handle_pull_request(self, handler):
        """Test handling pull request events."""
        event = WebhookEvent(
            event_type="pull_request",
            action="opened",
            payload={
                "action": "opened",
                "pull_request": {
                    "number": 1,
                    "title": "Test PR",
                    "state": "open",
                    "head": {"ref": "feature/test"},
                    "base": {"ref": "main"},
                },
            },
        )

        result = handler.handle_pull_request(event)

        assert result["event"] == "pull_request"
        assert result["action"] == "opened"
        assert result["pr_number"] == 1
        assert result["head_branch"] == "feature/test"

    def test_handle_workflow_run(self, handler):
        """Test handling workflow run events."""
        event = WebhookEvent(
            event_type="workflow_run",
            action="completed",
            payload={
                "action": "completed",
                "workflow": {"name": "Test Workflow"},
                "workflow_run": {
                    "status": "completed",
                    "conclusion": "success",
                    "html_url": "https://github.com/test/repo/actions/runs/123",
                },
            },
        )

        result = handler.handle_workflow_run(event)

        assert result["event"] == "workflow_run"
        assert result["action"] == "completed"
        assert result["status"] == "completed"
        assert result["conclusion"] == "success"

    def test_dispatch_push(self, handler):
        """Test dispatching push events."""
        event = WebhookEvent(
            event_type="push",
            action=None,
            payload={"ref": "refs/heads/main"},
        )

        result = handler.dispatch(event)
        assert result["event"] == "push"

    def test_dispatch_pull_request(self, handler):
        """Test dispatching pull request events."""
        event = WebhookEvent(
            event_type="pull_request",
            action="opened",
            payload={},
        )

        result = handler.dispatch(event)
        assert result["event"] == "pull_request"

    def test_dispatch_unknown(self, handler):
        """Test dispatching unknown events."""
        event = WebhookEvent(
            event_type="unknown_event",
            action=None,
            payload={},
        )

        result = handler.dispatch(event)
        assert "error" in result
