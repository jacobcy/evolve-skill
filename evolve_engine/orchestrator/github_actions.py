"""GitHub Actions integration for CI/CD workflows."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

import httpx

from evolve_engine.pkg.logger import get_logger

logger = get_logger(__name__)


class WorkflowStatus(str, Enum):
    """GitHub Actions workflow status."""
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    UNKNOWN = "unknown"


class Conclusion(str, Enum):
    """Workflow run conclusion."""
    SUCCESS = "success"
    FAILURE = "failure"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    ACTION_REQUIRED = "action_required"


@dataclass
class WorkflowRun:
    """GitHub Actions workflow run."""
    id: int
    name: str
    head_branch: str
    head_sha: str
    status: WorkflowStatus
    conclusion: Optional[Conclusion]
    html_url: str
    created_at: str
    updated_at: str


class GitHubActionsClient:
    """GitHub Actions API client."""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: str):
        self.token = token
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=30.0,
        )

    def _request(self, method: str, path: str, **kwargs) -> dict:
        """Make an API request."""
        response = self.client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}

    def list_workflow_runs(
        self,
        owner: str,
        repo: str,
        branch: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[WorkflowRun]:
        """List workflow runs."""
        params = {}
        if branch:
            params["branch"] = branch
        if status:
            params["status"] = status

        data = self._request(
            "GET",
            f"/repos/{owner}/{repo}/actions/runs",
            params=params
        )

        return [
            WorkflowRun(
                id=run["id"],
                name=run["name"],
                head_branch=run["head_branch"],
                head_sha=run["head_sha"],
                status=WorkflowStatus(run["status"]),
                conclusion=Conclusion(run["conclusion"]) if run.get("conclusion") else None,
                html_url=run["html_url"],
                created_at=run["created_at"],
                updated_at=run["updated_at"],
            )
            for run in data.get("workflow_runs", [])
        ]

    def get_workflow_run(
        self,
        owner: str,
        repo: str,
        run_id: int,
    ) -> WorkflowRun:
        """Get a specific workflow run."""
        data = self._request(
            "GET",
            f"/repos/{owner}/{repo}/actions/runs/{run_id}"
        )

        return WorkflowRun(
            id=data["id"],
            name=data["name"],
            head_branch=data["head_branch"],
            head_sha=data["head_sha"],
            status=WorkflowStatus(data["status"]),
            conclusion=Conclusion(data["conclusion"]) if data.get("conclusion") else None,
            html_url=data["html_url"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def cancel_workflow_run(
        self,
        owner: str,
        repo: str,
        run_id: int,
    ) -> dict:
        """Cancel a workflow run."""
        return self._request(
            "POST",
            f"/repos/{owner}/{repo}/actions/runs/{run_id}/cancel"
        )

    def rerun_workflow(
        self,
        owner: str,
        repo: str,
        run_id: int,
    ) -> dict:
        """Re-run a workflow."""
        return self._request(
            "POST",
            f"/repos/{owner}/{repo}/actions/runs/{run_id}/rerun"
        )

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
