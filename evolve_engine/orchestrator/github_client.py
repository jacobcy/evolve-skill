"""GitHub API client for PR and repository operations."""

from dataclasses import dataclass
from typing import Optional

import httpx

from evolve_engine.pkg.logger import get_logger

logger = get_logger(__name__)


@dataclass
class GitHubRepo:
    """GitHub repository reference."""
    owner: str
    name: str

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.name}"


@dataclass
class PullRequest:
    """Pull request data."""
    number: int
    title: str
    body: str
    head_branch: str
    base_branch: str
    state: str
    html_url: str
    created_at: str
    updated_at: str


class GitHubClient:
    """GitHub API client using httpx."""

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

    def _request(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> dict:
        """Make an API request."""
        response = self.client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}

    def get_repo(self, owner: str, name: str) -> dict:
        """Get repository information."""
        return self._request("GET", f"/repos/{owner}/{name}")

    def list_pulls(
        self,
        repo: GitHubRepo,
        state: str = "open",
        head: Optional[str] = None,
        base: Optional[str] = None,
    ) -> list[PullRequest]:
        """List pull requests."""
        params = {"state": state}
        if head:
            params["head"] = head
        if base:
            params["base"] = base

        data = self._request(
            "GET",
            f"/repos/{repo.full_name}/pulls",
            params=params
        )

        return [
            PullRequest(
                number=pr["number"],
                title=pr["title"],
                body=pr["body"] or "",
                head_branch=pr["head"]["ref"],
                base_branch=pr["base"]["ref"],
                state=pr["state"],
                html_url=pr["html_url"],
                created_at=pr["created_at"],
                updated_at=pr["updated_at"],
            )
            for pr in data
        ]

    def create_pull(
        self,
        repo: GitHubRepo,
        title: str,
        body: str,
        head_branch: str,
        base_branch: str,
        draft: bool = False,
    ) -> PullRequest:
        """Create a new pull request."""
        data = self._request(
            "POST",
            f"/repos/{repo.full_name}/pulls",
            json={
                "title": title,
                "body": body,
                "head": head_branch,
                "base": base_branch,
                "draft": draft,
            }
        )

        return PullRequest(
            number=data["number"],
            title=data["title"],
            body=data["body"] or "",
            head_branch=data["head"]["ref"],
            base_branch=data["base"]["ref"],
            state=data["state"],
            html_url=data["html_url"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def update_pull(
        self,
        repo: GitHubRepo,
        pr_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
    ) -> dict:
        """Update an existing pull request."""
        json_data = {}
        if title is not None:
            json_data["title"] = title
        if body is not None:
            json_data["body"] = body
        if state is not None:
            json_data["state"] = state

        return self._request(
            "PATCH",
            f"/repos/{repo.full_name}/pulls/{pr_number}",
            json=json_data
        )

    def get_pull(self, repo: GitHubRepo, pr_number: int) -> PullRequest:
        """Get a pull request by number."""
        data = self._request(
            "GET",
            f"/repos/{repo.full_name}/pulls/{pr_number}"
        )

        return PullRequest(
            number=data["number"],
            title=data["title"],
            body=data["body"] or "",
            head_branch=data["head"]["ref"],
            base_branch=data["base"]["ref"],
            state=data["state"],
            html_url=data["html_url"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
