"""Orchestrator - GitOps workflow management and CI/CD integration.

The Orchestrator is the scheduling layer that manages Git workflows,
PR automation, and CI/CD integrations (GitHub Actions, ArgoCD).
It completes the GitOps loop: Mutator commits → Orchestrator triggers deployment.
"""

from evolve_engine.orchestrator.config import OrchestratorConfig, GitConfig, GitHubConfig, ArgoCDConfig
from evolve_engine.orchestrator.git_workflow import GitWorkflowManager, GitWorkflowError
from evolve_engine.orchestrator.github_client import GitHubClient, GitHubRepo, PullRequest
from evolve_engine.orchestrator.pr_manager import PREvolutionWorkflow, EvolutionWorkflowManager, PREvolutionContext
from evolve_engine.orchestrator.argocd_client import ArgoCDClient, ArgoCDApplication, ArgoCDError
from evolve_engine.orchestrator.github_actions import GitHubActionsClient, WorkflowRun, WorkflowStatus, Conclusion
from evolve_engine.orchestrator.webhook_handler import WebhookHandler, WebhookEvent
from evolve_engine.orchestrator.evolution_coordinator import EvolutionCoordinator, EvolutionRequest

__all__ = [
    # Config
    "OrchestratorConfig",
    "GitConfig",
    "GitHubConfig",
    "ArgoCDConfig",
    # Git workflow
    "GitWorkflowManager",
    "GitWorkflowError",
    # GitHub
    "GitHubClient",
    "GitHubRepo",
    "PullRequest",
    # PR Manager
    "PREvolutionWorkflow",
    "EvolutionWorkflowManager",
    "PREvolutionContext",
    # ArgoCD
    "ArgoCDClient",
    "ArgoCDApplication",
    "ArgoCDError",
    # GitHub Actions
    "GitHubActionsClient",
    "WorkflowRun",
    "WorkflowStatus",
    "Conclusion",
    # Webhook
    "WebhookHandler",
    "WebhookEvent",
    # Evolution Coordinator
    "EvolutionCoordinator",
    "EvolutionRequest",
]
