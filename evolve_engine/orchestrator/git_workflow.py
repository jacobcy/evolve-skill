"""Git workflow management for GitOps operations."""

import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

from evolve_engine.pkg.logger import get_logger
from evolve_engine.orchestrator.config import GitConfig

logger = get_logger(__name__)


class GitWorkflowError(Exception):
    """Git workflow operation failed."""
    pass


class GitWorkflowManager:
    """Manages Git workflows for the Orchestrator layer.

    Handles branch creation, commits, PR preparation, and status tracking.
    Does NOT interact with Docker - pure Git operations only.
    """

    def __init__(self, config: GitConfig):
        self.config = config
        self.repo_path = Path(config.repo_path).resolve()
        self._validate_repo()

    def _validate_repo(self) -> None:
        """Validate that the path is a valid git repository."""
        git_dir = self.repo_path / ".git"
        if not git_dir.exists():
            raise GitWorkflowError(f"Not a git repository: {self.repo_path}")

    def _run_git(self, args: list[str], check: bool = True) -> subprocess.CompletedProcess:
        """Run a git command in the repository."""
        cmd = ["git", "-C", str(self.repo_path)] + args
        logger.debug("Running git command", command=" ".join(cmd))

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,  # We'll handle errors manually
        )

        if check and result.returncode != 0:
            raise GitWorkflowError(
                f"Git command failed: {' '.join(cmd)}\n"
                f"stdout: {result.stdout}\n"
                f"stderr: {result.stderr}"
            )

        return result

    def get_current_branch(self) -> str:
        """Get the name of the current branch."""
        result = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        return result.stdout.strip()

    def branch_exists(self, branch_name: str) -> bool:
        """Check if a branch exists locally or remotely."""
        try:
            self._run_git(["rev-parse", "--verify", branch_name], check=True)
            return True
        except GitWorkflowError:
            return False

    def create_branch(
        self,
        branch_name: str,
        base_branch: Optional[str] = None,
        checkout: bool = True,
    ) -> str:
        """Create a new branch from the specified base.

        Args:
            branch_name: Name for the new branch
            base_branch: Branch to create from (defaults to config.base_branch)
            checkout: Whether to checkout the new branch

        Returns:
            The name of the created branch
        """
        base = base_branch or self.config.base_branch

        # Ensure base branch exists locally
        if not self.branch_exists(base):
            # Try to fetch from remote
            try:
                self._run_git(["fetch", self.config.remote_name, base])
                self._run_git(["checkout", "-b", base, f"{self.config.remote_name}/{base}"])
            except GitWorkflowError:
                raise GitWorkflowError(f"Base branch '{base}' does not exist locally or remotely")

        # Create the new branch
        if checkout:
            self._run_git(["checkout", "-b", branch_name, base])
        else:
            self._run_git(["branch", branch_name, base])

        logger.info("Created branch", branch=branch_name, base=base)
        return branch_name

    def stage_files(self, paths: list[str]) -> None:
        """Stage files for commit."""
        for path in paths:
            full_path = self.repo_path / path
            if not full_path.exists():
                raise GitWorkflowError(f"Path does not exist: {path}")

        self._run_git(["add"] + paths)
        logger.debug("Staged files", paths=paths)

    def stage_all(self) -> None:
        """Stage all changes."""
        self._run_git(["add", "."])
        logger.debug("Staged all changes")

    def commit(
        self,
        message: str,
        author_name: Optional[str] = None,
        author_email: Optional[str] = None,
        allow_empty: bool = False,
    ) -> str:
        """Create a commit with the specified message.

        Returns:
            The commit SHA
        """
        env = {}
        if author_name:
            env["GIT_AUTHOR_NAME"] = author_name
        if author_email:
            env["GIT_AUTHOR_EMAIL"] = author_email

        cmd = ["commit", "-m", message]
        if allow_empty:
            cmd.append("--allow-empty")

        # Build environment variables for git command
        env_vars = []
        for key, value in env.items():
            env_vars.extend([f"{key}={value}"])

        if env_vars:
            # Use env command to set variables
            full_cmd = ["env"] + env_vars + ["git", "-C", str(self.repo_path)] + cmd
            result = subprocess.run(
                full_cmd,
                capture_output=True,
                text=True,
                check=True,
            )
        else:
            result = self._run_git(cmd)

        # Get the commit SHA
        sha_result = self._run_git(["rev-parse", "HEAD"])
        commit_sha = sha_result.stdout.strip()

        logger.info("Created commit", sha=commit_sha[:8], message=message[:50])
        return commit_sha

    def push(self, branch: Optional[str] = None, force: bool = False) -> None:
        """Push the current branch or specified branch to remote."""
        target_branch = branch or self.get_current_branch()
        remote = self.config.remote_name

        cmd = ["push", remote, target_branch]
        if force:
            cmd.append("--force-with-lease")

        self._run_git(cmd)
        logger.info("Pushed branch", branch=target_branch, remote=remote)

    def get_commit_log(
        self,
        branch: Optional[str] = None,
        since: Optional[str] = None,
        max_count: int = 10,
    ) -> list[dict]:
        """Get commit log entries."""
        target = branch or self.get_current_branch()

        cmd = ["log", f"--max-count={max_count}", "--format=%H|%s|%an|%ae|%ad", target]
        if since:
            cmd.extend(["--since", since])

        result = self._run_git(cmd)

        commits = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|", 4)
            if len(parts) == 5:
                commits.append({
                    "sha": parts[0],
                    "message": parts[1],
                    "author_name": parts[2],
                    "author_email": parts[3],
                    "date": parts[4],
                })

        return commits

    def has_uncommitted_changes(self) -> bool:
        """Check if there are uncommitted changes."""
        result = self._run_git(["status", "--porcelain"])
        return bool(result.stdout.strip())

    def get_branch_list(self, remote: bool = False) -> list[str]:
        """Get list of branches."""
        cmd = ["branch", "-a"] if remote else ["branch"]
        result = self._run_git(cmd)

        branches = []
        for line in result.stdout.split("\n"):
            line = line.strip()
            if line:
                # Remove leading * (current branch) and remotes/origin/
                if line.startswith("* "):
                    line = line[2:]
                if line.startswith("remotes/origin/"):
                    line = line[15:]
                if line not in branches:
                    branches.append(line)

        return branches

    def checkout_branch(self, branch_name: str, create: bool = False) -> None:
        """Checkout a branch."""
        if create:
            self._run_git(["checkout", "-b", branch_name])
        else:
            self._run_git(["checkout", branch_name])
        logger.info("Checked out branch", branch=branch_name, created=create)

    def delete_branch(
        self,
        branch_name: str,
        force: bool = False,
        remote: bool = False,
    ) -> None:
        """Delete a branch."""
        flag = "-D" if force else "-d"

        if remote:
            self._run_git(["push", self.config.remote_name, "--delete", branch_name])
        else:
            self._run_git(["branch", flag, branch_name])

        logger.info("Deleted branch", branch=branch_name, remote=remote)
