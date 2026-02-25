"""Pull Request manager for evolution workflow."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from evolve_engine.orchestrator.config import OrchestratorConfig
from evolve_engine.orchestrator.github_client import (
    GitHubClient,
    GitHubRepo,
    PullRequest,
)
from evolve_engine.pkg.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PREvolutionContext:
    """Context for creating evolution PRs."""
    generation_id: int
    trigger_reason: str
    root_cause_analysis: str
    mutation_summary: str
    source_branch: str = "main"
    evolution_branch: str = ""


class PREvolutionWorkflow:
    """Manages the evolution PR workflow from commit to deployment."""

    def __init__(self, config: OrchestratorConfig, github_token: str):
        self.config = config
        self.github = GitHubClient(github_token)
        self.repo = GitHubRepo(
            owner=config.github.owner,
            name=config.github.repo
        )

    def create_evolution_pr(
        self,
        context: PREvolutionContext,
    ) -> PullRequest:
        """Create a pull request for an evolution.

        Args:
            context: Evolution context with all necessary information

        Returns:
            The created pull request
        """
        # Generate branch name if not provided
        if not context.evolution_branch:
            context.evolution_branch = self._generate_branch_name(
                context.generation_id,
                context.trigger_reason,
            )

        # Generate PR title and body
        title = self._format_pr_title(context)
        body = self._format_pr_body(context)

        # Create the PR
        pr = self.github.create_pull(
            repo=self.repo,
            title=title,
            body=body,
            head_branch=context.evolution_branch,
            base_branch=context.source_branch,
            draft=False,
        )

        logger.info(
            "Created evolution PR",
            pr_number=pr.number,
            branch=context.evolution_branch,
            generation_id=context.generation_id,
        )

        return pr

    def _generate_branch_name(self, generation_id: int, trigger_reason: str) -> str:
        """Generate a branch name for the evolution."""
        # Sanitize trigger reason for branch name
        sanitized = "".join(
            c if c.isalnum() else "-"
            for c in trigger_reason.lower().replace(" ", "-")
        )[:30]

        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        return f"evolve/gen{generation_id}-{sanitized}-{timestamp}"

    def _format_pr_title(self, context: PREvolutionContext) -> str:
        """Format the PR title."""
        return self.config.git.pr_title_template.format(
            generation_id=context.generation_id,
            trigger_reason=context.trigger_reason,
        )

    def _format_pr_body(self, context: PREvolutionContext) -> str:
        """Format the PR body."""
        return self.config.git.pr_body_template.format(
            generation_id=context.generation_id,
            trigger_reason=context.trigger_reason,
            status="Ready for review",
            root_cause_analysis=context.root_cause_analysis,
            mutation_summary=context.mutation_summary,
        )

    def check_pr_status(self, pr_number: int) -> dict:
        """Check the status of a PR (CI, reviews, mergeable)."""
        pr = self.github.get_pull(self.repo, pr_number)

        # Get CI status (checks)
        checks_data = self.github._request(
            "GET",
            f"/repos/{self.repo.full_name}/commits/{pr.head_branch}/status"
        )

        return {
            "pr_number": pr.number,
            "state": pr.state,
            "mergeable": None,  # Would need additional API call
            "ci_state": checks_data.get("state", "unknown"),
            "ci_total": checks_data.get("total_count", 0),
        }

    def close(self) -> None:
        """Close the GitHub client."""
        self.github.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class EvolutionWorkflowManager:
    """High-level manager for the complete evolution workflow.

    Coordinates between:
    - Git workflow (branch creation, commits)
    - PR management (creation, status tracking)
    - CI/CD integration (GitHub Actions, ArgoCD)
    """

    def __init__(self, config: OrchestratorConfig, github_token: str):
        self.config = config
        self.pr_workflow = PREvolutionWorkflow(config, github_token)

    def create_evolution_branch(
        self,
        generation_id: int,
        base_branch: str = "main",
    ) -> str:
        """Create a new branch for an evolution.

        Returns:
            The name of the created branch
        """
        branch_name = f"evolve/gen{generation_id}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"

        # Note: This would integrate with the GitWorkflowManager from git_workflow.py
        # For now, return the generated name
        logger.info("Generated evolution branch name", branch=branch_name)
        return branch_name

    def submit_evolution(
        self,
        generation_id: int,
        trigger_reason: str,
        root_cause_analysis: str,
        mutation_summary: str,
        branch_name: str,
    ) -> PullRequest:
        """Submit an evolution as a pull request.

        This is the main entry point for the Orchestrator layer
        to submit mutations for deployment.
        """
        context = PREvolutionContext(
            generation_id=generation_id,
            trigger_reason=trigger_reason,
            root_cause_analysis=root_cause_analysis,
            mutation_summary=mutation_summary,
            evolution_branch=branch_name,
        )

        pr = self.pr_workflow.create_evolution_pr(context)

        logger.info(
            "Submitted evolution PR",
            pr_number=pr.number,
            generation_id=generation_id,
            url=pr.html_url,
        )

        return pr

    def check_deployment_status(self, pr_number: int) -> dict:
        """Check the deployment status of an evolution PR.

        Returns CI status, review status, and merge readiness.
        """
        return self.pr_workflow.check_pr_status(pr_number)

    def close(self) -> None:
        """Clean up resources."""
        self.pr_workflow.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
