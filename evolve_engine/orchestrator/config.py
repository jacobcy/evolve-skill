"""Orchestrator configuration."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings


class GitConfig(BaseSettings):
    """Git workflow configuration."""

    repo_path: Path = Field(default=Path("."), description="Path to git repository")
    remote_name: str = Field(default="origin", description="Git remote name")
    base_branch: str = Field(default="main", description="Base branch for PRs")

    # PR configuration
    auto_create_pr: bool = Field(default=True, description="Auto-create PRs on commit")
    pr_title_template: str = Field(
        default="[Evolve] Generation {generation_id} - {trigger_reason}",
        description="PR title template"
    )
    pr_body_template: str = Field(
        default="""## Evolution Summary

- **Generation:** {generation_id}
- **Trigger:** {trigger_reason}
- **Status:** {status}

### Root Cause Analysis
{root_cause_analysis}

### Changes
{mutation_summary}
""",
        description="PR body template"
    )


class GitHubConfig(BaseSettings):
    """GitHub API configuration."""

    enabled: bool = Field(default=False, description="Enable GitHub integration")
    token: str = Field(default="", description="GitHub API token")
    owner: str = Field(default="", description="Repository owner")
    repo: str = Field(default="", description="Repository name")

    # PR automation
    auto_merge: bool = Field(default=False, description="Auto-merge PRs on CI pass")
    require_reviews: int = Field(default=0, description="Required approving reviews")

    # Webhook (optional)
    webhook_secret: str = Field(default="", description="Webhook secret for verification")


class ArgoCDConfig(BaseSettings):
    """ArgoCD integration configuration."""

    enabled: bool = Field(default=False, description="Enable ArgoCD integration")
    server_url: str = Field(default="", description="ArgoCD server URL")
    token: str = Field(default="", description="ArgoCD API token")

    # Application configuration
    app_name: str = Field(default="evolve-engine", description="ArgoCD application name")
    namespace: str = Field(default="default", description="Kubernetes namespace")

    # Sync options
    auto_sync: bool = Field(default=True, description="Enable auto-sync")
    prune_resources: bool = Field(default=False, description="Prune resources on sync")


class OrchestratorConfig(BaseSettings):
    """Main orchestrator configuration."""

    # Component configs
    git: GitConfig = Field(default_factory=GitConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    argocd: ArgoCDConfig = Field(default_factory=ArgoCDConfig)

    # Workflow settings
    workflow_mode: Literal["local", "github", "argocd"] = Field(
        default="local",
        description="Workflow mode: local (git only), github (PR-based), or argocd"
    )

    # Polling intervals
    poll_interval_seconds: int = Field(
        default=60,
        description="Interval to poll for Git/CI status changes"
    )

    # Timeouts
    deployment_timeout_seconds: int = Field(
        default=300,
        description="Maximum time to wait for deployment completion"
    )
