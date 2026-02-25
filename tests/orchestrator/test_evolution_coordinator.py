"""Tests for evolution coordinator."""

import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock

from evolve_engine.orchestrator.config import OrchestratorConfig, GitConfig
from evolve_engine.orchestrator.evolution_coordinator import (
    EvolutionCoordinator,
    EvolutionRequest,
)
from evolve_engine.store import EvolutionTrigger, EvolutionStatus


class TestEvolutionRequest:
    """Test EvolutionRequest model."""

    def test_creation(self):
        """Test request creation."""
        request = EvolutionRequest(
            generation_id=1,
            trigger=EvolutionTrigger.MANUAL,
            trigger_reason="Test trigger",
            root_cause_analysis="Test RCA",
            mutation_payload='{"test": true}',
        )
        assert request.generation_id == 1
        assert request.trigger == EvolutionTrigger.MANUAL
        assert request.trigger_reason == "Test trigger"


class TestEvolutionCoordinator:
    """Test Evolution Coordinator."""

    @pytest.fixture
    def config(self):
        """Create test configuration."""
        config = OrchestratorConfig()
        config.git.repo_path = "."
        config.git.base_branch = "main"
        config.github.enabled = False
        return config

    @pytest.fixture
    def coordinator(self, config):
        """Create coordinator with mocked dependencies."""
        with patch("evolve_engine.orchestrator.evolution_coordinator.GitWorkflowManager") as mock_git:
            mock_workflow = MagicMock()
            mock_git.return_value = mock_workflow
            mock_workflow.branch_exists.return_value = True

            coordinator = EvolutionCoordinator(config, github_token=None)
            coordinator.git_workflow = mock_workflow
            yield coordinator

    @pytest.mark.asyncio
    async def test_submit_evolution_success(self, coordinator):
        """Test successful evolution submission."""
        with patch("evolve_engine.orchestrator.evolution_coordinator.get_session") as mock_session:
            mock_context = MagicMock()
            mock_context.__enter__ = Mock(return_value=mock_context)
            mock_context.__exit__ = Mock(return_value=False)
            mock_session.return_value = mock_context

            # Mock evolution object
            mock_evolution = MagicMock()
            mock_context.get.return_value = mock_evolution

            # Mock git workflow
            coordinator.git_workflow.branch_exists.return_value = True
            coordinator.git_workflow.has_uncommitted_changes.return_value = True
            coordinator.git_workflow.commit.return_value = "abc123"

            request = EvolutionRequest(
                generation_id=1,
                trigger=EvolutionTrigger.MANUAL,
                trigger_reason="Test trigger",
                root_cause_analysis="Test RCA",
                mutation_payload='{"test": true}',
            )

            result = await coordinator.submit_evolution(request)

            assert result["success"] is True
            assert result["branch"] is not None

    @pytest.mark.asyncio
    async def test_submit_evolution_updates_status(self, coordinator):
        """Test that evolution status is updated correctly."""
        with patch("evolve_engine.orchestrator.evolution_coordinator.get_session") as mock_session:
            mock_context = MagicMock()
            mock_context.__enter__ = Mock(return_value=mock_context)
            mock_context.__exit__ = Mock(return_value=False)
            mock_session.return_value = mock_context

            # Mock evolution object
            mock_evolution = MagicMock()
            mock_context.get.return_value = mock_evolution

            # Mock git workflow
            coordinator.git_workflow.branch_exists.return_value = True
            coordinator.git_workflow.has_uncommitted_changes.return_value = True
            coordinator.git_workflow.commit.return_value = "def456"

            request = EvolutionRequest(
                generation_id=1,
                trigger=EvolutionTrigger.TIME_THRESHOLD,
                trigger_reason="7 days uptime",
                root_cause_analysis="Aging code needs refresh",
                mutation_payload='{"action": "refresh"}',
            )

            result = await coordinator.submit_evolution(request)

            # Verify evolution status was updated to COMPLETED
            assert mock_evolution.status == EvolutionStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_submit_evolution_no_changes(self, coordinator):
        """Test evolution with no changes to commit."""
        with patch("evolve_engine.orchestrator.evolution_coordinator.get_session") as mock_session:
            mock_context = MagicMock()
            mock_context.__enter__ = Mock(return_value=mock_context)
            mock_context.__exit__ = Mock(return_value=False)
            mock_session.return_value = mock_context

            mock_evolution = MagicMock()
            mock_context.get.return_value = mock_evolution

            coordinator.git_workflow.branch_exists.return_value = True
            coordinator.git_workflow.has_uncommitted_changes.return_value = False

            request = EvolutionRequest(
                generation_id=1,
                trigger=EvolutionTrigger.MANUAL,
                trigger_reason="Test",
                root_cause_analysis="Test",
                mutation_payload="{}",
            )

            result = await coordinator.submit_evolution(request)

            # Should succeed even with no changes
            assert result["success"] is True

    def test_generate_branch_name(self, coordinator):
        """Test branch name generation."""
        request = EvolutionRequest(
            generation_id=1,
            trigger=EvolutionTrigger.MANUAL,
            trigger_reason="Test trigger reason",
            root_cause_analysis="Test RCA",
            mutation_payload="{}",
        )

        branch_name = coordinator._generate_branch_name(request)

        assert "evolve" in branch_name
        assert "gen1" in branch_name

    def test_generate_commit_message(self, coordinator):
        """Test commit message generation."""
        request = EvolutionRequest(
            generation_id=1,
            trigger=EvolutionTrigger.MANUAL,
            trigger_reason="Test trigger",
            root_cause_analysis="A" * 300,  # Test truncation
            mutation_payload="{}",
        )

        message = coordinator._generate_commit_message(request)

        assert "Generation 1" in message
        assert "Test trigger" in message
        assert len(message) < 400  # Should be truncated

    @pytest.mark.asyncio
    async def test_submit_evolution_creates_pr_when_github_enabled(self, config):
        """Test PR creation when GitHub is enabled."""
        config.github.enabled = True
        config.github.owner = "test-owner"
        config.github.repo = "test-repo"

        with patch("evolve_engine.orchestrator.evolution_coordinator.GitWorkflowManager") as mock_git:
            mock_workflow = MagicMock()
            mock_git.return_value = mock_workflow
            mock_workflow.branch_exists.return_value = True
            mock_workflow.has_uncommitted_changes.return_value = True
            mock_workflow.commit.return_value = "abc123"

            coordinator = EvolutionCoordinator(config, github_token="test-token")
            coordinator.git_workflow = mock_workflow

            with patch("evolve_engine.orchestrator.evolution_coordinator.get_session") as mock_session:
                mock_context = MagicMock()
                mock_context.__enter__ = Mock(return_value=mock_context)
                mock_context.__exit__ = Mock(return_value=False)
                mock_session.return_value = mock_context

                mock_evolution = MagicMock()
                mock_context.get.return_value = mock_evolution

                with patch("evolve_engine.orchestrator.github_client.GitHubClient") as mock_github:
                    mock_client = MagicMock()
                    mock_github.return_value.__enter__.return_value = mock_client
                    mock_github.return_value.__exit__.return_value = False
                    mock_client.create_pull.return_value = MagicMock(
                        html_url="https://github.com/test/repo/pull/1"
                    )

                    request = EvolutionRequest(
                        generation_id=1,
                        trigger=EvolutionTrigger.MANUAL,
                        trigger_reason="Test",
                        root_cause_analysis="Test",
                        mutation_payload="{}",
                    )

                    result = await coordinator.submit_evolution(request)

                    # PR should be created
                    assert result["pr_url"] is not None
