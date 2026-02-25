"""Mutation Engine - GitOps-driven mutation execution.

This module provides the core functionality for executing mutations:
- Git operations (apply patches, commit changes)
- Config updates (YAML/JSON patches)
- Validation (syntax, logic, integration)
- Rollback on failure
"""

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from evolve_engine.pkg.logger import get_logger
from evolve_engine.internal.mutation.schema import (
    ConfigChange,
    FilePatch,
    Mutation,
    MutationPlan,
    MutationResult,
    MutationType,
    ValidationResult,
)

logger = get_logger(__name__)


class MutationEngine:
    """Engine for executing GitOps-driven mutations."""

    def __init__(self, repo_path: str | Path | None = None):
        """Initialize the mutation engine.

        Args:
            repo_path: Path to the git repository. If None, uses current directory.
        """
        self.repo_path = Path(repo_path) if repo_path else Path.cwd()
        self._validate_repo()

    def _validate_repo(self) -> None:
        """Validate that the path is a valid git repository."""
        git_dir = self.repo_path / ".git"
        if not git_dir.exists():
            raise ValueError(f"Not a git repository: {self.repo_path}")

    def _run_git_command(
        self,
        args: list[str],
        check: bool = True,
        capture_output: bool = True,
    ) -> subprocess.CompletedProcess:
        """Run a git command in the repository."""
        cmd = ["git", "-C", str(self.repo_path)] + args
        logger.debug("Running git command", command=" ".join(cmd))
        return subprocess.run(
            cmd,
            check=check,
            capture_output=capture_output,
            text=True,
        )

    def validate_mutation(self, mutation: Mutation) -> ValidationResult:
        """Validate a mutation before applying.

        Args:
            mutation: The mutation to validate

        Returns:
            ValidationResult with success status and any errors/warnings
        """
        errors = []
        warnings = []

        # Type-specific validation
        if mutation.type == MutationType.FILE_PATCH:
            if not mutation.file_patch:
                errors.append("File patch mutation requires file_patch data")
            else:
                result = self._validate_file_patch(mutation.file_patch)
                errors.extend(result.get("errors", []))
                warnings.extend(result.get("warnings", []))

        elif mutation.type == MutationType.CONFIG_UPDATE:
            if not mutation.config_change:
                errors.append("Config update mutation requires config_change data")
            else:
                result = self._validate_config_change(mutation.config_change)
                errors.extend(result.get("errors", []))
                warnings.extend(result.get("warnings", []))

        elif mutation.type == MutationType.COMMAND:
            if not mutation.command:
                errors.append("Command mutation requires command data")

        # Add mutation-level validation
        if not mutation.description:
            warnings.append("Mutation has no description")

        success = len(errors) == 0

        return ValidationResult(
            success=success,
            errors=errors,
            warnings=warnings,
            mutation_id=mutation.id,
        )

    def _validate_file_patch(self, patch: FilePatch) -> dict:
        """Validate a file patch."""
        errors = []
        warnings = []

        # Check if target file exists
        target_path = self.repo_path / patch.target_file
        if not target_path.exists() and patch.change_type != "add":
            errors.append(f"Target file does not exist: {patch.target_file}")

        # Validate patch format
        if not patch.patch_content:
            errors.append("Patch content is empty")
        elif "---" not in patch.patch_content or "+++" not in patch.patch_content:
            errors.append("Patch does not appear to be in unified diff format")

        return {"errors": errors, "warnings": warnings}

    def _validate_config_change(self, change: ConfigChange) -> dict:
        """Validate a config change."""
        errors = []
        warnings = []

        # Check key format
        if not change.key:
            errors.append("Config key is required")
        elif "." not in change.key and change.scope == "global":
            warnings.append(f"Global config key '{change.key}' has no namespace")

        # Check value
        if change.new_value is None:
            warnings.append(f"New value for '{change.key}' is None (will delete)")

        return {"errors": errors, "warnings": warnings}

    async def apply_mutation(self, mutation: Mutation, validate: bool = True) -> MutationResult:
        """Apply a mutation to the system.

        Args:
            mutation: The mutation to apply
            validate: Whether to validate before applying

        Returns:
            MutationResult with success status and details
        """
        applied_at = datetime.utcnow().isoformat()

        # Validate if requested
        if validate:
            validation = self.validate_mutation(mutation)
            if not validation.success:
                return MutationResult(
                    success=False,
                    mutation_id=mutation.id,
                    applied_at=applied_at,
                    error_message=f"Validation failed: {'; '.join(validation.errors)}",
                    validation_result=validation,
                )

        try:
            # Apply based on type
            if mutation.type == MutationType.FILE_PATCH:
                result = await self._apply_file_patch(mutation)
            elif mutation.type == MutationType.CONFIG_UPDATE:
                result = await self._apply_config_change(mutation)
            elif mutation.type == MutationType.COMMAND:
                result = await self._apply_command(mutation)
            elif mutation.type == MutationType.GITOPS_SYNC:
                result = await self._apply_gitops_sync(mutation)
            else:
                result = MutationResult(
                    success=False,
                    mutation_id=mutation.id,
                    applied_at=applied_at,
                    error_message=f"Unknown mutation type: {mutation.type}",
                )

            return result

        except Exception as e:
            logger.exception("Failed to apply mutation", mutation_id=mutation.id, error=str(e))
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=applied_at,
                error_message=f"Application failed: {str(e)}",
            )

    async def _apply_file_patch(self, mutation: Mutation) -> MutationResult:
        """Apply a file patch mutation."""
        patch = mutation.file_patch
        if not patch:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message="No file patch data provided",
            )

        target_path = self.repo_path / patch.target_file

        # Handle different change types
        if patch.change_type == "add":
            # Create new file
            target_path.parent.mkdir(parents=True, exist_ok=True)
            # Extract new content from patch
            new_content = self._extract_new_content_from_patch(patch.patch_content)
            target_path.write_text(new_content)

        elif patch.change_type == "delete":
            # Delete file
            if target_path.exists():
                target_path.unlink()

        elif patch.change_type == "rename":
            # Rename file
            if patch.new_file_path and target_path.exists():
                new_path = self.repo_path / patch.new_file_path
                new_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.rename(new_path)

        else:  # modify (default)
            # Apply unified diff patch
            self._apply_unified_diff(target_path, patch.patch_content)

        return MutationResult(
            success=True,
            mutation_id=mutation.id,
            applied_at=datetime.utcnow().isoformat(),
        )

    def _extract_new_content_from_patch(self, patch_content: str) -> str:
        """Extract new content from a unified diff patch."""
        lines = patch_content.split("\n")
        new_lines = []
        in_hunk = False

        for line in lines:
            if line.startswith("@@"):
                in_hunk = True
                continue
            if in_hunk:
                if line.startswith("+"):
                    new_lines.append(line[1:])
                elif line.startswith("-"):
                    continue
                elif not line.startswith("\\"):
                    new_lines.append(line)

        return "\n".join(new_lines)

    def _apply_unified_diff(self, target_path: Path, patch_content: str) -> None:
        """Apply a unified diff patch to a file.

        This is a simplified implementation. For production use,
        consider using a proper patch library like `patch`.
        """
        if not target_path.exists():
            raise FileNotFoundError(f"Target file does not exist: {target_path}")

        # Read original content
        original_content = target_path.read_text()
        original_lines = original_content.split("\n")

        # Parse and apply patches
        lines = patch_content.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i]

            # Look for hunk header
            if line.startswith("@@"):
                # Parse hunk header: @@ -start,len +start,len @@
                match = __import__('re').match(r'@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@', line)
                if match:
                    old_start = int(match.group(1))
                    old_len = int(match.group(2) or 1)
                    new_start = int(match.group(3))
                    new_len = int(match.group(4) or 1)

                    # Apply hunk
                    i += 1
                    old_lines = []
                    new_lines = []

                    while i < len(lines) and not lines[i].startswith("@@"):
                        hunk_line = lines[i]
                        if hunk_line.startswith("+"):
                            new_lines.append(hunk_line[1:])
                        elif hunk_line.startswith("-"):
                            old_lines.append(hunk_line[1:])
                        elif not hunk_line.startswith("\\"):  # Skip "\ No newline at end of file"
                            old_lines.append(hunk_line)
                            new_lines.append(hunk_line)
                        i += 1

                    # Apply the hunk to original_lines
                    # This is simplified - real implementation would handle overlapping hunks
                    start_idx = old_start - 1
                    end_idx = start_idx + len(old_lines)
                    original_lines[start_idx:end_idx] = new_lines

                else:
                    i += 1
            else:
                i += 1

        # Write modified content
        new_content = "\n".join(original_lines)
        target_path.write_text(new_content)

    async def _apply_config_change(self, mutation: Mutation) -> "MutationResult":
        """Apply a config change mutation."""
        config = mutation.config_change
        if not config:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message="No config change data provided",
            )

        # Determine config file path based on scope
        if config.scope == "global":
            config_path = self.repo_path / "config" / "evolve_engine.yaml"
        elif config.scope == "generation":
            config_path = self.repo_path / "config" / "generation.yaml"
        else:
            # Component-specific config
            config_path = self.repo_path / "config" / f"{config.scope}.yaml"

        # Load existing config
        if config_path.exists():
            with open(config_path) as f:
                current_config = yaml.safe_load(f) or {}
        else:
            current_config = {}

        # Apply change using dot-notation key
        keys = config.key.split(".")
        target = current_config
        for key in keys[:-1]:
            if key not in target:
                target[key] = {}
            target = target[key]
        target[keys[-1]] = config.new_value

        # Save config
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, "w") as f:
            yaml.dump(current_config, f, default_flow_style=False)

        return MutationResult(
            success=True,
            mutation_id=mutation.id,
            applied_at=datetime.utcnow().isoformat(),
        )

    async def _apply_command(self, mutation: Mutation) -> "MutationResult":
        """Apply a command mutation."""
        command = mutation.command
        if not command:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message="No command data provided",
            )

        try:
            # Run command
            result = subprocess.run(
                [command.command] + command.args,
                cwd=command.cwd or self.repo_path,
                capture_output=True,
                text=True,
                timeout=command.timeout,
            )

            if result.returncode == 0:
                return MutationResult(
                    success=True,
                    mutation_id=mutation.id,
                    applied_at=datetime.utcnow().isoformat(),
                )
            else:
                return MutationResult(
                    success=False,
                    mutation_id=mutation.id,
                    applied_at=datetime.utcnow().isoformat(),
                    error_message=f"Command failed with exit code {result.returncode}: {result.stderr}",
                )

        except subprocess.TimeoutExpired:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message=f"Command timed out after {command.timeout} seconds",
            )
        except Exception as e:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message=f"Command execution failed: {str(e)}",
            )

    async def _apply_gitops_sync(self, mutation: Mutation) -> "MutationResult":
        """Apply a GitOps sync mutation."""
        gitops_ref = mutation.gitops_ref
        if not gitops_ref:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message="No gitops_ref provided",
            )

        try:
            # Fetch latest changes
            result = self._run_git_command(["fetch", "origin"])

            # Checkout or pull the specified ref
            result = self._run_git_command(["checkout", gitops_ref])

            # Pull if it's a branch
            try:
                self._run_git_command(["pull", "origin", gitops_ref])
            except subprocess.CalledProcessError:
                # Not a branch or no remote, ignore
                pass

            return MutationResult(
                success=True,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
            )

        except subprocess.CalledProcessError as e:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message=f"GitOps sync failed: {e.stderr}",
            )
        except Exception as e:
            return MutationResult(
                success=False,
                mutation_id=mutation.id,
                applied_at=datetime.utcnow().isoformat(),
                error_message=f"GitOps sync error: {str(e)}",
            )

    async def apply_plan(self, plan: MutationPlan, validate: bool = True) -> list[MutationResult]:
        """Apply a mutation plan.

        Args:
            plan: The mutation plan to apply
            validate: Whether to validate each mutation before applying

        Returns:
            List of MutationResults for each mutation
        """
        results = []

        # Validate all mutations first if requested
        if validate:
            for mutation in plan.mutations:
                validation = self.validate_mutation(mutation)
                if not validation.success:
                    # Stop and return partial results
                    result = MutationResult(
                        success=False,
                        mutation_id=mutation.id,
                        applied_at=datetime.utcnow().isoformat(),
                        error_message=f"Validation failed: {'; '.join(validation.errors)}",
                        validation_result=validation,
                    )
                    results.append(result)
                    return results

        # Apply mutations in order
        for mutation in plan.mutations:
            result = await self.apply_mutation(mutation, validate=False)
            results.append(result)

            # If a mutation fails, optionally rollback
            if not result.success:
                logger.warning(
                    "Mutation failed, considering rollback",
                    mutation_id=mutation.id,
                    error=result.error_message,
                )
                # TODO: Implement rollback logic
                break

        return results

    async def rollback_mutation(self, mutation: Mutation, result: MutationResult) -> MutationResult:
        """Rollback a failed mutation.

        Args:
            mutation: The mutation to rollback
            result: The failed result (contains rollback info)

        Returns:
            MutationResult for the rollback operation
        """
        # TODO: Implement rollback logic
        # This would involve:
        # 1. Restoring original files from backups
        # 2. Reverting config changes
        # 3. Undoing command effects (if possible)

        return MutationResult(
            success=False,  # Rollback not yet implemented
            mutation_id=mutation.id,
            applied_at=datetime.utcnow().isoformat(),
            error_message="Rollback not yet implemented",
        )


def create_config_change_mutation(
    key: str,
    new_value: Any,
    old_value: Any | None = None,
    scope: str = "global",
    reason: str = "",
) -> Mutation:
    """Helper to create a config change mutation.

    Args:
        key: Configuration key (dot-notation)
        new_value: New value to set
        old_value: Previous value (for validation)
        scope: Config scope (global, generation, component)
        reason: Reason for the change

    Returns:
        Configured Mutation instance
    """
    config_change = ConfigChange(
        key=key,
        old_value=old_value,
        new_value=new_value,
        scope=scope,
        reason=reason or f"Update {key} to {new_value}",
    )

    return Mutation(
        id=f"config-{key.replace('.', '-')}-{int(__import__('time').time())}",
        type=MutationType.CONFIG_CHANGE,
        description=reason or f"Update {key} configuration",
        config_change=config_change,
        priority=50,
        created_at=datetime.utcnow().isoformat(),
        created_by="system",
    )


def create_file_patch_mutation(
    file_path: str,
    patch_content: str,
    reason: str,
    change_type: str = "modify",
) -> Mutation:
    """Helper to create a file patch mutation.

    Args:
        file_path: Path to the file
        patch_content: Unified diff patch content
        reason: Reason for the change
        change_type: Type of change (add, modify, delete, rename)

    Returns:
        Configured Mutation instance
    """
    file_patch = FilePatch(
        target_file=file_path,
        patch_content=patch_content,
        change_type=change_type,
        reason=reason,
    )

    return Mutation(
        id=f"patch-{file_path.replace('/', '-')}-{int(__import__('time').time())}",
        type=MutationType.FILE_PATCH,
        description=reason,
        file_patch=file_patch,
        priority=60,
        created_at=datetime.utcnow().isoformat(),
        created_by="system",
    )
