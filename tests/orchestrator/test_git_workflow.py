"""Tests for Git workflow manager."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from evolve_engine.orchestrator.config import GitConfig
from evolve_engine.orchestrator.git_workflow import GitWorkflowManager, GitWorkflowError


class TestGitWorkflowManager:
    """Test Git workflow manager."""

    @pytest.fixture
    def mock_git_config(self, tmp_path):
        """Create a mock git config with temp repo."""
        # Create a temp git repo
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        subprocess = MagicMock()
        subprocess.run.return_value = Mock(returncode=0, stdout="", stderr="")

        with patch("subprocess.run", subprocess.run):
            # Create .git directory to make it a valid repo
            git_dir = repo_path / ".git"
            git_dir.mkdir()

            config = GitConfig(repo_path=repo_path)
            yield config, repo_path

    def test_validate_repo_success(self, tmp_path):
        """Test repository validation with valid repo."""
        git_dir = tmp_path / ".git"
        git_dir.mkdir()

        config = GitConfig(repo_path=tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            assert manager.repo_path == tmp_path.resolve()

    def test_validate_repo_failure(self, tmp_path):
        """Test repository validation with invalid repo."""
        config = GitConfig(repo_path=tmp_path)
        with pytest.raises(GitWorkflowError, match="Not a git repository"):
            GitWorkflowManager(config)

    def test_get_current_branch(self, mock_git_config):
        """Test getting current branch."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="main\n", stderr="")
            manager = GitWorkflowManager(config)
            branch = manager.get_current_branch()
            assert branch == "main"

    def test_branch_exists_true(self, mock_git_config):
        """Test branch exists returns True."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            assert manager.branch_exists("main") is True

    def test_branch_exists_false(self, mock_git_config):
        """Test branch exists returns False."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=1, stdout="", stderr="fatal: bad reference")
            manager = GitWorkflowManager(config)
            assert manager.branch_exists("nonexistent") is False

    def test_stage_files(self, mock_git_config):
        """Test staging files."""
        config, repo_path = mock_git_config
        test_file = repo_path / "test.txt"
        test_file.write_text("test")

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            manager.stage_files(["test.txt"])
            mock_run.assert_called()

    def test_stage_files_nonexistent(self, mock_git_config):
        """Test staging nonexistent file raises error."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            with pytest.raises(GitWorkflowError, match="does not exist"):
                manager.stage_files(["nonexistent.txt"])

    def test_commit(self, mock_git_config):
        """Test creating a commit."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            sha = manager.commit("Test commit")
            assert sha == ""  # Will be stripped from empty stdout

    def test_has_uncommitted_changes_true(self, mock_git_config):
        """Test detecting uncommitted changes."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout=" M test.txt\n", stderr="")
            manager = GitWorkflowManager(config)
            assert manager.has_uncommitted_changes() is True

    def test_has_uncommitted_changes_false(self, mock_git_config):
        """Test no uncommitted changes."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            assert manager.has_uncommitted_changes() is False

    def test_get_branch_list(self, mock_git_config):
        """Test getting branch list."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="* main\n  feature/test\n  remotes/origin/main\n",
                stderr=""
            )
            manager = GitWorkflowManager(config)
            branches = manager.get_branch_list()
            assert "main" in branches
            assert "feature/test" in branches

    def test_checkout_branch(self, mock_git_config):
        """Test checking out a branch."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            manager.checkout_branch("main")
            mock_run.assert_called()

    def test_delete_branch(self, mock_git_config):
        """Test deleting a branch."""
        config, repo_path = mock_git_config
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            manager = GitWorkflowManager(config)
            manager.delete_branch("feature/test")
            mock_run.assert_called()
