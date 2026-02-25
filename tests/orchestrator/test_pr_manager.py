"""Tests for PR manager."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from evolve_engine.orchestrator.config import OrchestratorConfig, GitConfig, GitHubConfig
from evolve_engine.orchestrator.pr_manager import (
    PREvolutionWorkflow,
    EvolutionWorkflowManager,
    PREvolutionContext,
)
from evolve_engine.orchestrator.github_client import GitHubClient, GitHubRepo, PullRequest


class TestPREvolutionContext:
    """Test PR Evolution Context."""

    def test_creation(self):
        """Test context creation."""
        context = PREvolutionContext(
            generation_id=1,
            trigger_reason="Test trigger",
            root_cause_analysis="Test RCA",
            mutation_summary="Test mutations",
        )
        assert context.generation_id == 1
        assert context.trigger_reason == "Test trigger"
        assert context.source_branch == "main"
        assert context.evolution_branch == ""


class TestPREvolutionWorkflow:
    """Test PR Evolution Workflow."""

    @pytest.fixture
    def config(self):
        """Create test configuration."""
        config = OrchestratorConfig()
        config.github.owner = "test-owner"
        config.github.repo = "test-repo"
        return config

    @pytest.fixture
    def workflow(self, config):
        """Create workflow with mocked GitHub client."""
        with patch("evolve_engine.orchestrator.pr_manager.GitHubClient") as mock_client:
            mock_github = MagicMock()
            mock_client.return_value = mock_github

            workflow = PREvolutionWorkflow(config, "test-token")
            workflow.github = mock_github
            yield workflow, mock_github

    def test_create_evolution_pr(self, workflow):
        """Test creating evolution PR."""
        workflow, mock_github = workflow

        # Mock the GitHub client's create_pull method
        mock_pr = PullRequest(
            number=1,
            title="[Evolve] Generation 1 - Test trigger",
            body="Test body",
            head_branch="evolve/gen1-test-trigger-20240101-120000",
            base_branch="main",
            state="open",
            html_url="https://github.com/test/repo/pull/1",
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
        )
        mock_github.create_pull.return_value = mock_pr

        context = PREvolutionContext(
            generation_id=1,
            trigger_reason="Test trigger",
            root_cause_analysis="Test RCA",
            mutation_summary="Test mutations",
        )

        pr = workflow.create_evolution_pr(context)

        assert pr.number == 1
        assert "Evolve" in pr.title
        mock_github.create_pull.assert_called_once()

    def test_generate_branch_name(self, workflow):
        """Test branch name generation."""
        workflow, _ = workflow

        branch_name = workflow._generate_branch_name(1, "Test Trigger Reason")

        assert "evolve" in branch_name
        assert "gen1" in branch_name
        assert len(branch_name) > 10

    def test_format_pr_title(self, workflow):
        """Test PR title formatting."""
        workflow, _ = workflow

        context = PREvolutionContext(
            generation_id=1,
            trigger_reason="Time threshold",
            root_cause_analysis="Test RCA",
            mutation_summary="Test mutations",
        )

        title = workflow._format_pr_title(context)
        assert "1" in title
        assert "Time threshold" in title

    def test_format_pr_body(self, workflow):
        """Test PR body formatting."""
        workflow, _ = workflow

        context = PREvolutionContext(
            generation_id=1,
            trigger_reason="Test trigger",
            root_cause_analysis="Test RCA content",
            mutation_summary="Test mutation summary",
        )

        body = workflow._format_pr_body(context)
        assert "1" in body
        assert "Test RCA content" in body
        assert "Test mutation summary" in body


class TestEvolutionWorkflowManager:
    """Test Evolution Workflow Manager."""

    @pytest.fixture
    def config(self):
        """Create test configuration."""
        config = OrchestratorConfig()
        config.github.owner = "test-owner"
        config.github.repo = "test-repo"
        return config

    @pytest.fixture
    def manager(self, config):
        """Create manager with mocked PR workflow."""
        with patch("evolve_engine.orchestrator.pr_manager.PREvolutionWorkflow") as mock_workflow:
            mock_pr = MagicMock()
            mock_workflow.return_value = mock_pr

            manager = EvolutionWorkflowManager(config, "test-token")
            manager.pr_workflow = mock_pr
            yield manager, mock_pr

    def test_create_evolution_branch(self, manager):
        """Test evolution branch creation."""
        manager, _ = manager

        branch_name = manager.create_evolution_branch(1)

        assert "evolve" in branch_name
        assert "gen1" in branch_name

    def test_submit_evolution(self, manager):
        """Test submitting evolution."""
        manager, mock_pr = manager

        mock_pr.create_evolution_pr.return_value = PullRequest(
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

        pr = manager.submit_evolution(
            generation_id=1,
            trigger_reason="Test trigger",
            root_cause_analysis="Test RCA",
            mutation_summary="Test mutations",
            branch_name="feature/test",
        )

        assert pr is not None
        mock_pr.create_evolution_pr.assert_called_once()

    def test_check_deployment_status(self, manager):
        """Test checking deployment status."""
        manager, mock_pr = manager

        mock_pr.check_pr_status.return_value = {
            "pr_number": 1,
            "state": "open",
            "ci_state": "success",
        }

        status = manager.check_deployment_status(1)

        assert status["pr_number"] == 1
        assert status["ci_state"] == "success"
