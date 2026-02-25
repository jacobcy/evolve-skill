"""Tests for GitHub client."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from evolve_engine.orchestrator.github_client import (
    GitHubClient,
    GitHubRepo,
    PullRequest,
)


class TestGitHubRepo:
    """Test GitHub repository model."""

    def test_full_name(self):
        """Test full name property."""
        repo = GitHubRepo(owner="test-owner", name="test-repo")
        assert repo.full_name == "test-owner/test-repo"


class TestPullRequest:
    """Test PullRequest model."""

    def test_creation(self):
        """Test PullRequest creation."""
        pr = PullRequest(
            number=1,
            title="Test PR",
            body="Test body",
            head_branch="feature/test",
            base_branch="main",
            state="open",
            html_url="https://github.com/test/repo/pull/1",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
        )
        assert pr.number == 1
        assert pr.title == "Test PR"
        assert pr.state == "open"


class TestGitHubClient:
    """Test GitHub API client."""

    @pytest.fixture
    def client(self):
        """Create a GitHub client with mocked HTTP client."""
        with patch("httpx.Client") as mock_client:
            mock_http = MagicMock()
            mock_client.return_value = mock_http
            client = GitHubClient("test-token")
            client.client = mock_http
            yield client

    def test_init(self):
        """Test client initialization."""
        with patch("httpx.Client") as mock_client:
            mock_client.return_value = MagicMock()
            client = GitHubClient("test-token")
            assert client.token == "test-token"
            assert client.BASE_URL == "https://api.github.com"

    def test_get_repo(self, client):
        """Test getting repository info."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "name": "test-repo",
            "owner": {"login": "test-owner"},
        }
        mock_response.content = b'{"name": "test-repo"}'
        client.client.request.return_value = mock_response

        result = client.get_repo("test-owner", "test-repo")
        assert result["name"] == "test-repo"

    def test_list_pulls(self, client):
        """Test listing pull requests."""
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "number": 1,
                "title": "Test PR",
                "body": "Test body",
                "head": {"ref": "feature/test"},
                "base": {"ref": "main"},
                "state": "open",
                "html_url": "https://github.com/test/repo/pull/1",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            }
        ]
        mock_response.content = b'[...]'
        client.client.request.return_value = mock_response

        repo = GitHubRepo(owner="test", name="repo")
        pulls = client.list_pulls(repo)

        assert len(pulls) == 1
        assert pulls[0].title == "Test PR"

    def test_create_pull(self, client):
        """Test creating a pull request."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "number": 1,
            "title": "New PR",
            "body": "PR body",
            "head": {"ref": "feature/new"},
            "base": {"ref": "main"},
            "state": "open",
            "html_url": "https://github.com/test/repo/pull/1",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        mock_response.content = b'{...}'
        client.client.request.return_value = mock_response

        repo = GitHubRepo(owner="test", name="repo")
        pr = client.create_pull(
            repo=repo,
            title="New PR",
            body="PR body",
            head_branch="feature/new",
            base_branch="main",
        )

        assert pr.number == 1
        assert pr.title == "New PR"

    def test_update_pull(self, client):
        """Test updating a pull request."""
        mock_response = Mock()
        mock_response.json.return_value = {}
        mock_response.content = b'{}'
        client.client.request.return_value = mock_response

        repo = GitHubRepo(owner="test", name="repo")
        result = client.update_pull(repo, 1, title="Updated Title")

        assert result == {}

    def test_get_pull(self, client):
        """Test getting a pull request."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "number": 1,
            "title": "Test PR",
            "body": "Test body",
            "head": {"ref": "feature/test"},
            "base": {"ref": "main"},
            "state": "open",
            "html_url": "https://github.com/test/repo/pull/1",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        mock_response.content = b'{...}'
        client.client.request.return_value = mock_response

        repo = GitHubRepo(owner="test", name="repo")
        pr = client.get_pull(repo, 1)

        assert pr.number == 1
        assert pr.title == "Test PR"

    def test_context_manager(self):
        """Test client as context manager."""
        with patch("httpx.Client") as mock_client:
            mock_http = MagicMock()
            mock_client.return_value = mock_http

            with GitHubClient("token") as client:
                pass

            mock_http.close.assert_called_once()
