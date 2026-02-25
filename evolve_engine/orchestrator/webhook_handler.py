"""Webhook handler for GitHub and CI/CD events."""

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Callable, Optional

from evolve_engine.pkg.logger import get_logger

logger = get_logger(__name__)


@dataclass
class WebhookEvent:
    """Parsed webhook event."""
    event_type: str
    action: Optional[str]
    payload: dict


class WebhookHandler:
    """Handle incoming webhooks from GitHub.

    Supports:
    - push events
    - pull request events
    - workflow run events
    - check run events
    """

    def __init__(self, secret: Optional[str] = None):
        self.secret = secret
        self.handlers: dict[str, Callable] = {}

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature."""
        if not self.secret:
            logger.warning("No webhook secret configured, skipping verification")
            return True

        expected_signature = "sha256=" + hmac.new(
            self.secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_signature, signature)

    def parse_event(self, event_type: str, payload: dict) -> WebhookEvent:
        """Parse a webhook event."""
        action = payload.get("action")

        return WebhookEvent(
            event_type=event_type,
            action=action,
            payload=payload,
        )

    def handle_push(self, event: WebhookEvent) -> dict:
        """Handle push events."""
        payload = event.payload

        ref = payload.get("ref", "")
        branch = ref.replace("refs/heads/", "")
        commits = payload.get("commits", [])
        head_commit = payload.get("head_commit")

        logger.info(
            "Push event received",
            branch=branch,
            commits_count=len(commits),
        )

        return {
            "event": "push",
            "branch": branch,
            "commits": commits,
            "head_commit": head_commit,
        }

    def handle_pull_request(self, event: WebhookEvent) -> dict:
        """Handle pull request events."""
        payload = event.payload
        pr = payload.get("pull_request", {})

        logger.info(
            "Pull request event",
            action=event.action,
            pr_number=pr.get("number"),
            title=pr.get("title"),
        )

        return {
            "event": "pull_request",
            "action": event.action,
            "pr_number": pr.get("number"),
            "title": pr.get("title"),
            "state": pr.get("state"),
            "head_branch": pr.get("head", {}).get("ref"),
            "base_branch": pr.get("base", {}).get("ref"),
        }

    def handle_workflow_run(self, event: WebhookEvent) -> dict:
        """Handle workflow run events."""
        payload = event.payload
        workflow_run = payload.get("workflow_run", {})
        workflow = payload.get("workflow", {})

        logger.info(
            "Workflow run event",
            action=event.action,
            workflow_name=workflow.get("name"),
            status=workflow_run.get("status"),
            conclusion=workflow_run.get("conclusion"),
        )

        return {
            "event": "workflow_run",
            "action": event.action,
            "workflow_name": workflow.get("name"),
            "status": workflow_run.get("status"),
            "conclusion": workflow_run.get("conclusion"),
            "html_url": workflow_run.get("html_url"),
        }

    def dispatch(self, event: WebhookEvent) -> dict:
        """Dispatch event to appropriate handler."""
        handlers = {
            "push": self.handle_push,
            "pull_request": self.handle_pull_request,
            "workflow_run": self.handle_workflow_run,
        }

        handler = handlers.get(event.event_type)
        if handler:
            return handler(event)

        logger.warning("No handler for event type", event_type=event.event_type)
        return {"error": "unknown event type"}
