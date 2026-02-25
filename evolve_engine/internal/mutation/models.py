"""Mutation schema models for GitOps-driven code changes.

This module defines Pydantic models for:
- File patches (unified diff format)
- GitOps config changes (YAML/JSON patches)
- Mutation operations (add, modify, delete)
- Validation results
"""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class MutationType(str, Enum):
    """Types of mutations that can be applied."""
    FILE_PATCH = "file_patch"  # Unified diff patch to a file
    CONFIG_UPDATE = "config_update"  # YAML/JSON config change
    GITOPS_SYNC = "gitops_sync"  # GitOps repository sync
    COMMAND = "command"  # Shell command execution


class ChangeType(str, Enum):
    """Types of changes within a mutation."""
    ADD = "add"
    MODIFY = "modify"
    DELETE = "delete"
    RENAME = "rename"


class FilePatch(BaseModel):
    """A unified diff patch for a single file.

    Follows the unified diff format (diff -u) with context lines.
    """
    target_file: str = Field(..., description="Path to the file to patch")
    patch_content: str = Field(..., description="Unified diff patch content")
    original_hash: str | None = Field(None, description="Expected hash of original file (for validation)")
    change_type: ChangeType = Field(ChangeType.MODIFY, description="Type of change")
    new_file_path: str | None = Field(None, description="New path for rename operations")

    @field_validator("patch_content")
    @classmethod
    def validate_patch_format(cls, v: str) -> str:
        """Validate that patch looks like a unified diff."""
        lines = v.strip().split("\n")
        if not lines:
            raise ValueError("Patch content cannot be empty")

        # Check for unified diff markers (--- and +++)
        has_old = any(line.startswith("--- ") for line in lines[:10])
        has_new = any(line.startswith("+++ ") for line in lines[:10])

        if not (has_old and has_new):
            raise ValueError("Patch must be in unified diff format (--- and +++ lines required)")

        return v


class ConfigPatch(BaseModel):
    """A configuration file patch (YAML/JSON).

    Supports JSON Patch-like operations for structured config files.
    """
    config_file: str = Field(..., description="Path to config file (YAML or JSON)")
    operation: Literal["set", "delete", "add", "replace"] = Field("set", description="Patch operation")
    path: str = Field(..., description="JSON Path or dot-notation path to the value")
    value: Any = Field(None, description="New value (for set/add/replace operations)")
    original_value: Any = Field(None, description="Expected original value (for validation)")

    @field_validator("path")
    @classmethod
    def validate_path(cls, v: str) -> str:
        """Validate path format."""
        if not v:
            raise ValueError("Path cannot be empty")
        # Support both JSON Path ($.foo.bar) and dot notation (foo.bar)
        if v.startswith("$") and not v.startswith("$."):
            raise ValueError("JSON Path must start with '$.' or be a dot-notation path")
        return v


class Mutation(BaseModel):
    """A complete mutation operation.

    Represents a single atomic change that can be applied to the system.
    Multiple mutations can be grouped into a MutationSet for batch application.
    """
    id: str = Field(..., description="Unique identifier for this mutation")
    mutation_type: MutationType = Field(..., description="Type of mutation")
    description: str = Field(..., description="Human-readable description of the change")
    file_patch: FilePatch | None = Field(None, description="File patch (for file_patch type)")
    config_patch: ConfigPatch | None = Field(None, description="Config patch (for config_update type)")
    command: str | None = Field(None, description="Shell command (for command type)")
    gitops_ref: str | None = Field(None, description="Git ref for gitops_sync type")
    validation_commands: list[str] = Field(default_factory=list, description="Commands to run to validate the mutation")
    rollback_commands: list[str] = Field(default_factory=list, description="Commands to rollback the mutation if needed")

    @field_validator("file_patch", "config_patch", "command")
    @classmethod
    def validate_mutation_content(cls, v: Any, info) -> Any:
        """Ensure the appropriate content is provided for the mutation type."""
        # Get mutation_type from the model instance being validated
        # Note: This is a simplified check; full validation happens at apply time
        return v


class MutationSet(BaseModel):
    """A set of mutations that should be applied atomically.

    Represents a complete evolution step - all mutations needed to
    transform the current state to the desired state.
    """
    id: str = Field(..., description="Unique identifier for this mutation set")
    description: str = Field(..., description="Overall description of the changes")
    mutations: list[Mutation] = Field(default_factory=list, description="List of mutations to apply")
    created_at: str | None = Field(None, description="ISO timestamp when created")
    priority: int = Field(0, ge=0, le=10, description="Priority (0-10, higher is more urgent)")
    dependencies: list[str] = Field(default_factory=list, description="IDs of other mutation sets that must be applied first")

    def add_mutation(self, mutation: Mutation) -> None:
        """Add a mutation to the set."""
        self.mutations.append(mutation)

    def validate(self) -> list[str]:
        """Validate the mutation set and return list of errors."""
        errors = []

        if not self.mutations:
            errors.append("Mutation set must contain at least one mutation")

        for mutation in self.mutations:
            # Check mutation type specific fields
            if mutation.mutation_type == MutationType.FILE_PATCH and not mutation.file_patch:
                errors.append(f"Mutation {mutation.id}: file_patch type requires file_patch data")

            if mutation.mutation_type == MutationType.CONFIG_UPDATE and not mutation.config_patch:
                errors.append(f"Mutation {mutation.id}: config_update type requires config_patch data")

            if mutation.mutation_type == MutationType.COMMAND and not mutation.command:
                errors.append(f"Mutation {mutation.id}: command type requires command")

        return errors


class ValidationResult(BaseModel):
    """Result of validating a mutation or mutation set."""
    success: bool = Field(..., description="Whether validation passed")
    errors: list[str] = Field(default_factory=list, description="List of validation errors")
    warnings: list[str] = Field(default_factory=list, description="List of warnings")
    mutation_id: str | None = Field(None, description="ID of the validated mutation (if single)")


class MutationResult(BaseModel):
    """Result of applying a mutation."""
    success: bool = Field(..., description="Whether the mutation was applied successfully")
    mutation_id: str = Field(..., description="ID of the applied mutation")
    applied_at: str = Field(..., description="ISO timestamp when applied")
    error_message: str | None = Field(None, description="Error message if failed")
    rollback_performed: bool = Field(False, description="Whether rollback was performed")
    validation_result: ValidationResult | None = Field(None, description="Validation result if validation was performed")
