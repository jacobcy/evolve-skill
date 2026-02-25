"""Mutation schema definitions.

This module defines the Pydantic models for code mutations,
including GitOps config changes and file patches.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MutationType(str, Enum):
    """Types of mutations that can be applied."""
    CONFIG_CHANGE = "config_change"  # GitOps config change
    FILE_PATCH = "file_patch"  # File patch (diff)
    FILE_CREATE = "file_create"  # Create new file
    FILE_DELETE = "file_delete"  # Delete file
    COMMAND = "command"  # Execute command


class ConfigChange(BaseModel):
    """A GitOps configuration change.

    This represents a change to a configuration value that should be
    applied to the system configuration.
    """
    key: str = Field(..., description="Configuration key (dot-notation)")
    old_value: Any = Field(None, description="Previous value")
    new_value: Any = Field(..., description="New value")
    scope: str = Field("global", description="Scope: global, generation, or component")
    reason: str = Field(..., description="Reason for this change")

    class Config:
        json_schema_extra = {
            "example": {
                "key": "evolution.survival_cost",
                "old_value": 0.5,
                "new_value": 0.3,
                "scope": "global",
                "reason": "Reduce economic pressure to improve survival rate",
            }
        }


class FilePatch(BaseModel):
    """A file patch (diff) to apply.

    This represents a code change to an existing file.
    """
    file_path: str = Field(..., description="Path to the file")
    old_content: str | None = Field(None, description="Old content to replace (None = append)")
    new_content: str = Field(..., description="New content")
    patch_type: str = Field("replace", description="Type: replace, insert, delete")
    line_start: int | None = Field(None, description="Starting line number (1-indexed)")
    line_end: int | None = Field(None, description="Ending line number")
    reason: str = Field(..., description="Reason for this change")

    class Config:
        json_schema_extra = {
            "example": {
                "file_path": "evolve_engine/core/economy_engine.py",
                "old_content": "    survival_cost = 0.5",
                "new_content": "    survival_cost = 0.3",
                "reason": "Reduce economic pressure",
            }
        }


class FileCreate(BaseModel):
    """Create a new file.

    This represents the creation of a new file with content.
    """
    file_path: str = Field(..., description="Path for the new file")
    content: str = Field(..., description="File content")
    reason: str = Field(..., description="Reason for creating this file")


class FileDelete(BaseModel):
    """Delete a file.

    This represents the deletion of an existing file.
    """
    file_path: str = Field(..., description="Path to the file to delete")
    reason: str = Field(..., description="Reason for deleting this file")


class Command(BaseModel):
    """Execute a command.

    This represents a command to be executed as part of the mutation.
    """
    command: str = Field(..., description="Command to execute")
    args: list[str] = Field(default_factory=list, description="Command arguments")
    cwd: str | None = Field(None, description="Working directory")
    reason: str = Field(..., description="Reason for executing this command")
    timeout: int = Field(60, description="Timeout in seconds")


class Mutation(BaseModel):
    """A single mutation to be applied.

    This is the top-level model representing a mutation that can be
    applied to the system.
    """
    id: str = Field(..., description="Unique mutation ID")
    type: MutationType = Field(..., description="Type of mutation")
    description: str = Field(..., description="Human-readable description")
    priority: int = Field(default=0, ge=0, le=100, description="Priority (0-100, higher = more urgent)")
    created_at: str = Field(..., description="ISO timestamp when created")
    created_by: str = Field(..., description="Entity that created this mutation (system, user, ai)")

    # Mutation payloads (only one should be set based on type)
    config_change: ConfigChange | None = None
    file_patch: FilePatch | None = None
    file_create: FileCreate | None = None
    file_delete: FileDelete | None = None
    command: Command | None = None

    # Validation and application
    validation_result: dict[str, Any] | None = Field(None, description="Validation results")
    applied_at: str | None = Field(None, description="ISO timestamp when applied")
    applied_by: str | None = Field(None, description="Entity that applied this mutation")
    application_result: dict[str, Any] | None = Field(None, description="Application results")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "mut-123456",
                "type": "config_change",
                "description": "Reduce survival cost to improve agent longevity",
                "priority": 80,
                "created_at": "2024-01-15T10:30:00Z",
                "created_by": "ai-analyzer",
                "config_change": {
                    "key": "evolution.survival_cost",
                    "old_value": 0.5,
                    "new_value": 0.3,
                    "scope": "global",
                    "reason": "Reduce economic pressure to improve survival rate",
                },
            }
        }


class MutationPlan(BaseModel):
    """A plan containing multiple mutations to be applied together."""
    id: str = Field(..., description="Unique plan ID")
    description: str = Field(..., description="Human-readable description of the plan")
    mutations: list[Mutation] = Field(default_factory=list, description="List of mutations in order")
    created_at: str = Field(..., description="ISO timestamp when created")
    created_by: str = Field(..., description="Entity that created this plan")

    # Execution tracking
    status: str = Field("pending", description="Status: pending, validated, applying, completed, failed")
    validation_results: list[dict[str, Any]] = Field(default_factory=list)
    applied_at: str | None = None
    application_results: list[dict[str, Any]] = Field(default_factory=list)

    def add_mutation(self, mutation: Mutation) -> None:
        """Add a mutation to the plan."""
        self.mutations.append(mutation)

    def get_mutations_by_type(self, mutation_type: MutationType) -> list[Mutation]:
        """Get all mutations of a specific type."""
        return [m for m in self.mutations if m.type == mutation_type]

    def get_high_priority_mutations(self, threshold: int = 70) -> list[Mutation]:
        """Get mutations with priority above the threshold."""
        return [m for m in self.mutations if m.priority >= threshold]


class ValidationResult(BaseModel):
    """Result of validating a mutation."""
    success: bool = Field(..., description="Whether validation passed")
    errors: list[str] = Field(default_factory=list, description="List of validation errors")
    warnings: list[str] = Field(default_factory=list, description="List of validation warnings")
    mutation_id: str | None = Field(None, description="ID of the validated mutation")


class MutationResult(BaseModel):
    """Result of applying a mutation."""
    success: bool = Field(..., description="Whether the mutation was applied successfully")
    mutation_id: str = Field(..., description="ID of the applied mutation")
    applied_at: str = Field(..., description="ISO timestamp when applied")
    error_message: str | None = Field(None, description="Error message if failed")
    rollback_performed: bool = Field(False, description="Whether rollback was performed")
    validation_result: ValidationResult | None = Field(None, description="Validation result if validation was performed")
