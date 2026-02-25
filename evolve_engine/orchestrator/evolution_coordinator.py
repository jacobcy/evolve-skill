"""Evolution Coordinator - orchestrates the complete evolution workflow.

This module integrates all three layers:
- Worker: Produces errors
- Mutator: Analyzes errors, generates mutations
- Orchestrator: Submits mutations to Git, triggers deployment
"""

from dataclasses import dataclass
from typing import Optional

from evolve_engine.pkg.logger import get_logger
from evolve_engine.store import (
    Evolution,
    EvolutionTrigger,
    EvolutionStatus,
    Generation,
    get_session,
)
from evolve_engine.orchestrator.config import OrchestratorConfig
from evolve_engine.orchestrator.git_workflow import GitWorkflowManager

logger = get_logger(__name__)


@dataclass
class EvolutionRequest:
    """Request for an evolution."""
    generation_id: int
    trigger: EvolutionTrigger
    trigger_reason: str
    root_cause_analysis: str
    mutation_payload: str


class EvolutionCoordinator:
    """Coordinates the complete evolution workflow across all three layers.

    Flow:
    1. Receive evolution request (from Mutator)
    2. Create Git branch for evolution
    3. Apply mutations
    4. Commit changes
    5. Create PR (if GitHub enabled)
    6. Wait for CI/deployment
    7. Update Evolution record in database
    """

    def __init__(
        self,
        config: OrchestratorConfig,
        github_token: Optional[str] = None,
    ):
        self.config = config
        self.github_token = github_token
        self.git_workflow = GitWorkflowManager(config.git)

    async def submit_evolution(
        self,
        request: EvolutionRequest,
    ) -> dict:
        """Submit an evolution for deployment.

        This is the main entry point from the Mutator layer.
        It handles the complete workflow from commit to deployment.
        """
        logger.info(
            "Submitting evolution",
            generation_id=request.generation_id,
            trigger=request.trigger.value,
        )

        try:
            # Step 1: Update evolution status in database
            with get_session() as session:
                evolution = session.get(Evolution, request.generation_id)
                if evolution:
                    evolution.status = EvolutionStatus.COMMITTING
                    session.add(evolution)

            # Step 2: Create evolution branch
            branch_name = self._generate_branch_name(request)
            base_branch = self.config.git.base_branch

            if not self.git_workflow.branch_exists(base_branch):
                logger.warning(
                    "Base branch does not exist, using main",
                    base_branch=base_branch,
                )
                base_branch = "main"

            self.git_workflow.create_branch(branch_name, base_branch)

            # Step 3: Stage and commit mutations
            self.git_workflow.stage_all()

            commit_message = self._generate_commit_message(request)
            if self.git_workflow.has_uncommitted_changes():
                commit_sha = self.git_workflow.commit(commit_message)
            else:
                logger.info("No changes to commit")
                commit_sha = None

            # Step 4: Push to remote
            self.git_workflow.push(branch_name)

            # Step 5: Create PR (if GitHub is enabled)
            pr_url = None
            if self.config.github.enabled and self.github_token:
                pr_url = await self._create_github_pr(request, branch_name)

            # Step 6: Update evolution record
            with get_session() as session:
                evolution = session.get(Evolution, request.generation_id)
                if evolution:
                    evolution.status = EvolutionStatus.COMPLETED
                    evolution.git_commit_sha = commit_sha
                    evolution.git_pr_url = pr_url
                    evolution.mutation_payload = request.mutation_payload
                    evolution.root_cause_analysis = request.root_cause_analysis
                    session.add(evolution)

            result = {
                "success": True,
                "generation_id": request.generation_id,
                "branch": branch_name,
                "commit_sha": commit_sha,
                "pr_url": pr_url,
            }

            logger.info(
                "Evolution submitted successfully",
                generation_id=request.generation_id,
                pr_url=pr_url,
            )

            # Switch back to base branch
            self.git_workflow.checkout_branch(base_branch)

            return result

        except Exception as e:
            logger.exception(
                "Evolution submission failed",
                generation_id=request.generation_id,
                error=str(e),
            )

            # Update evolution status to failed
            with get_session() as session:
                evolution = session.get(Evolution, request.generation_id)
                if evolution:
                    evolution.status = EvolutionStatus.FAILED
                    evolution.error_message = str(e)
                    session.add(evolution)

            return {
                "success": False,
                "generation_id": request.generation_id,
                "error": str(e),
            }

    def _generate_branch_name(self, request: EvolutionRequest) -> str:
        """Generate a branch name for the evolution."""
        import time
        timestamp = int(time.time())
        sanitized_reason = "".join(
            c if c.isalnum() else "-"
            for c in request.trigger_reason.lower().replace(" ", "-")
        )[:30]

        return f"evolve/gen{request.generation_id}-{sanitized_reason}-{timestamp}"

    def _generate_commit_message(self, request: EvolutionRequest) -> str:
        """Generate a commit message for the evolution."""
        return f"""[Evolve] Generation {request.generation_id}

Trigger: {request.trigger_reason}
Root Cause: {request.root_cause_analysis[:200]}
"""

    async def _create_github_pr(
        self,
        request: EvolutionRequest,
        branch_name: str,
    ) -> str:
        """Create a GitHub PR for the evolution."""
        from evolve_engine.orchestrator.github_client import GitHubClient, GitHubRepo

        with GitHubClient(self.github_token) as client:
            repo = GitHubRepo(
                owner=self.config.github.owner,
                name=self.config.github.repo,
            )

            pr = client.create_pull(
                repo=repo,
                title=f"[Evolve] Generation {request.generation_id} - {request.trigger_reason}",
                body=f"""## Evolution Summary

- **Generation:** {request.generation_id}
- **Trigger:** {request.trigger_reason}

### Root Cause Analysis
{request.root_cause_analysis}

### Mutation
```json
{request.mutation_payload}
```
""",
                head_branch=branch_name,
                base_branch=self.config.git.base_branch,
            )

            return pr.html_url
