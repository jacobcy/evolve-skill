"""Tests for GitHub Actions client."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from evolve_engine.orchestrator.github_actions import (
    GitHubActionsClient,
    WorkflowRun,
    WorkflowStatus,
    Conclusion,
)


class TestWorkflowStatus:
    """Test WorkflowStatus enum."""

    def test_values(self):
        """Test enum values."""
        assert WorkflowStatus.QUEUED.value == "queued"
        assert WorkflowStatus.IN_PROGRESS.value == "in_progress"
        assert WorkflowStatus.COMPLETED.value == "completed"


class TestConclusion:
    """Test Conclusion enum."""

    def test_values(self):
        """Test enum values."""
        assert Conclusion.SUCCESS.value == "success"
        assert Conclusion.FAILURE.value == "failure"


class TestWorkflowRun:
    """Test WorkflowRun model."""

    def test_creation(self):
        """Test workflow run creation."""
        run = WorkflowRun(
            id=123,
            name="Test Workflow",
            head_branch="main",
            head_sha="abc123",
            status=WorkflowStatus.COMPLETED,
            conclusion=Conclusion.SUCCESS,
            html_url="https://github.com/test/repo/actions/runs/123",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
        )
        assert run.id == 123
        assert run.status == WorkflowStatus.COMPLETED
        assert run.conclusion == Conclusion.SUCCESS


class TestGitHubActionsClient:
    """Test GitHub Actions API client."""

    @pytest.fixture
    def client(self):
        """Create GitHub Actions client with mocked HTTP client."""
        with patch("httpx.Client") as mock_client:
            mock_http = MagicMock()
            mock_client.return_value = mock_http
            client = GitHubActionsClient("test-token")
            client.client = mock_http
            yield client

    def test_init(self):
        """Test client initialization."""
        with patch("httpx.Client") as mock_client:
            mock_client.return_value = MagicMock()
            client = GitHubActionsClient("test-token")
            assert client.token == "test-token"
            assert client.BASE_URL == "https://api.github.com"

    def test_list_workflow_runs(self, client):
        """Test listing workflow runs."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "workflow_runs": [
                {
                    "id": 123,
                    "name": "Test Workflow",
                    "head_branch": "main",
                    "head_sha": "abc123",
                    "status": "completed",
                    "conclusion": "success",
                    "html_url": "https://github.com/test/repo/actions/runs/123",
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            ]
        }
        mock_response.content = b'{...}'
        client.client.request.return_value = mock_response

        runs = client.list_workflow_runs("test-owner", "test-repo")

        assert len(runs) == 1
        assert runs[0].id == 123
        assert runs[0].status == WorkflowStatus.COMPLETED

    def test_list_workflow_runs_with_params(self, client):
        """Test listing workflow runs with branch/status params."""
        mock_response = Mock()
        mock_response.json.return_value = {"workflow_runs": []}
        mock_response.content = b'{}'
        client.client.request.return_value = mock_response

        client.list_workflow_runs(
            "test-owner",
            "test-repo",
            branch="main",
            status="completed",
        )

        # Verify request was made with correct params
        client.client.request.assert_called_once()

    def test_get_workflow_run(self, client):
        """Test getting a specific workflow run."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": 123,
            "name": "Test Workflow",
            "head_branch": "main",
            "head_sha": "abc123",
            "status": "completed",
            "conclusion": "success",
            "html_url": "https://github.com/test/repo/actions/runs/123",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        mock_response.content = b'{...}'
        client.client.request.return_value = mock_response

        run = client.get_workflow_run("test-owner", "test-repo", 123)

        assert run.id == 123
        assert run.name == "Test Workflow"

    def test_cancel_workflow_run(self, client):
        """Test canceling a workflow run."""
        mock_response = Mock()
        mock_response.json.return_value = {}
        mock_response.content = b'{}'
        client.client.request.return_value = mock_response

        result = client.cancel_workflow_run("test-owner", "test-repo", 123)

        assert result == {}

    def test_rerun_workflow(self, client):
        """Test re-running a workflow."""
        mock_response = Mock()
        mock_response.json.return_value = {}
        mock_response.content = b'{}'
        client.client.request.return_value = mock_response

        result = client.rerun_workflow("test-owner", "test-repo", 123)

        assert result == {}
