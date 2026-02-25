"""Tests for ArgoCD client."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from evolve_engine.orchestrator.argocd_client import (
    ArgoCDClient,
    ArgoCDApplication,
    ArgoCDError,
)


class TestArgoCDApplication:
    """Test ArgoCD Application model."""

    def test_creation(self):
        """Test application creation."""
        app = ArgoCDApplication(
            name="test-app",
            namespace="default",
            repo_url="https://github.com/test/repo",
            path=".",
            target_revision="main",
            sync_status="Synced",
            health_status="Healthy",
        )
        assert app.name == "test-app"
        assert app.sync_status == "Synced"
        assert app.health_status == "Healthy"


class TestArgoCDClient:
    """Test ArgoCD API client."""

    @pytest.fixture
    def client(self):
        """Create ArgoCD client with mocked HTTP client."""
        with patch("httpx.Client") as mock_client:
            mock_http = MagicMock()
            mock_client.return_value = mock_http
            client = ArgoCDClient("https://argocd.example.com", "test-token")
            client.client = mock_http
            yield client

    def test_init(self):
        """Test client initialization."""
        with patch("httpx.Client") as mock_client:
            mock_client.return_value = MagicMock()
            client = ArgoCDClient("https://argocd.example.com", "test-token")
            assert client.server_url == "https://argocd.example.com"
            assert client.token == "test-token"

    def test_init_strips_trailing_slash(self):
        """Test trailing slash is stripped from URL."""
        with patch("httpx.Client") as mock_client:
            mock_client.return_value = MagicMock()
            client = ArgoCDClient("https://argocd.example.com/", "token")
            assert client.server_url == "https://argocd.example.com"

    def test_get_application(self, client):
        """Test getting application status."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "metadata": {"name": "test-app"},
            "spec": {
                "destination": {"namespace": "default"},
                "source": {
                    "repoURL": "https://github.com/test/repo",
                    "path": ".",
                    "targetRevision": "main",
                },
            },
            "status": {
                "sync": {"status": "Synced"},
                "health": {"status": "Healthy"},
                "operationState": {"finishedAt": "2024-01-01T00:00:00Z"},
            },
        }
        mock_response.content = b'{...}'
        client.client.request.return_value = mock_response

        app = client.get_application("test-app")

        assert app.name == "test-app"
        assert app.sync_status == "Synced"
        assert app.health_status == "Healthy"

    def test_get_application_error(self, client):
        """Test API error handling."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.text = "Application not found"
        client.client.request.return_value = mock_response

        with pytest.raises(ArgoCDError):
            client.get_application("nonexistent")

    def test_sync_application(self, client):
        """Test triggering application sync."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"metadata": {"name": "test-app"}}
        mock_response.content = b'{}'
        client.client.request.return_value = mock_response

        result = client.sync_application("test-app")

        assert result["metadata"]["name"] == "test-app"

    def test_wait_for_sync_success(self, client):
        """Test waiting for sync success."""
        # Mock get_application to return synced status on second call
        call_count = [0]

        def mock_get_application(name):
            call_count[0] += 1
            if call_count[0] >= 2:
                return ArgoCDApplication(
                    name=name,
                    namespace="default",
                    repo_url="",
                    path="",
                    target_revision="",
                    sync_status="Synced",
                    health_status="Healthy",
                )
            else:
                return ArgoCDApplication(
                    name=name,
                    namespace="default",
                    repo_url="",
                    path="",
                    target_revision="",
                    sync_status="OutOfSync",
                    health_status="Progressing",
                )

        with patch.object(client, "get_application", side_effect=mock_get_application):
            with patch("time.sleep"):  # Don't actually sleep
                app = client.wait_for_sync("test-app", timeout_seconds=5, interval_seconds=1)

        assert app.sync_status == "Synced"

    def test_wait_for_sync_timeout(self, client):
        """Test sync timeout."""
        with patch.object(client, "get_application") as mock_get:
            mock_get.return_value = ArgoCDApplication(
                name="test-app",
                namespace="default",
                repo_url="",
                path="",
                target_revision="",
                sync_status="OutOfSync",
                health_status="Progressing",
            )

            with patch("time.sleep"):
                with pytest.raises(ArgoCDError, match="Timeout"):
                    client.wait_for_sync("test-app", timeout_seconds=1, interval_seconds=0)

    def test_context_manager(self):
        """Test client as context manager."""
        with patch("httpx.Client") as mock_client:
            mock_http = MagicMock()
            mock_client.return_value = mock_http

            with ArgoCDClient("https://argocd.example.com", "token") as client:
                pass

            mock_http.close.assert_called_once()
