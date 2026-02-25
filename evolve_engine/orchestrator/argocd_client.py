"""ArgoCD API client for GitOps deployment management."""

from dataclasses import dataclass
from typing import Optional

import httpx

from evolve_engine.pkg.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ArgoCDApplication:
    """ArgoCD application status."""
    name: str
    namespace: str
    repo_url: str
    path: str
    target_revision: str
    sync_status: str  # Synced, OutOfSync, Unknown
    health_status: str  # Healthy, Progressing, Degraded, Suspended, Missing, Unknown
    last_sync_at: Optional[str] = None


class ArgoCDError(Exception):
    """ArgoCD operation failed."""
    pass


class ArgoCDClient:
    """ArgoCD API client for deployment management.

    Provides integration with ArgoCD for GitOps-based deployments.
    Used by the Orchestrator to trigger and monitor deployments.
    """

    def __init__(self, server_url: str, token: str):
        """
        Args:
            server_url: ArgoCD server URL (e.g., "https://argocd.example.com")
            token: ArgoCD API token
        """
        self.server_url = server_url.rstrip("/")
        self.token = token
        self.client = httpx.Client(
            base_url=f"{self.server_url}/api/v1",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
            verify=False,  # TODO: Configure proper SSL verification
        )

    def _request(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> dict:
        """Make an API request."""
        response = self.client.request(method, path, **kwargs)

        if response.status_code >= 400:
            raise ArgoCDError(
                f"ArgoCD API error: {response.status_code} - {response.text}"
            )

        return response.json() if response.content else {}

    def get_application(self, name: str) -> ArgoCDApplication:
        """Get application status."""
        data = self._request("GET", f"/applications/{name}")

        spec = data.get("spec", {})
        source = spec.get("source", {})
        status = data.get("status", {})

        return ArgoCDApplication(
            name=data["metadata"]["name"],
            namespace=spec.get("destination", {}).get("namespace", "default"),
            repo_url=source.get("repoURL", ""),
            path=source.get("path", ""),
            target_revision=source.get("targetRevision", "HEAD"),
            sync_status=status.get("sync", {}).get("status", "Unknown"),
            health_status=status.get("health", {}).get("status", "Unknown"),
            last_sync_at=status.get("operationState", {}).get("finishedAt"),
        )

    def sync_application(
        self,
        name: str,
        prune: bool = False,
        dry_run: bool = False,
    ) -> dict:
        """Trigger application sync."""
        return self._request(
            "POST",
            f"/applications/{name}/sync",
            json={
                "prune": prune,
                "dryRun": dry_run,
            }
        )

    def wait_for_sync(
        self,
        name: str,
        timeout_seconds: int = 300,
        interval_seconds: int = 10,
    ) -> ArgoCDApplication:
        """Wait for application to sync."""
        import time

        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            app = self.get_application(name)

            if app.sync_status == "Synced":
                logger.info(
                    "Application synced",
                    app=name,
                    health=app.health_status,
                )
                return app

            logger.debug(
                "Waiting for sync",
                app=name,
                sync_status=app.sync_status,
                elapsed=int(time.time() - start_time),
            )
            time.sleep(interval_seconds)

        raise ArgoCDError(f"Timeout waiting for {name} to sync")

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
