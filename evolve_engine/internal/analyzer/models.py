"""Root Cause Analysis models."""

from typing import Any

from pydantic import BaseModel, Field


class ErrorContext(BaseModel):
    """Context information for an error."""
    code_snippet: str | None = Field(None, description="Relevant code snippet")
    related_files: list[str] = Field(default_factory=list, description="Files related to the error")
    recent_changes: list[str] = Field(default_factory=list, description="Recent changes that might have caused the error")


class RootCause(BaseModel):
    """Root cause analysis result."""
    error_type: str = Field(..., description="Type of error")
    error_message: str = Field(..., description="Error message")
    root_cause: str = Field(..., description="Root cause explanation")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence level")
    affected_component: str | None = Field(None, description="Component affected by the error")


class SuggestedFix(BaseModel):
    """Suggested fix for an error."""
    description: str = Field(..., description="Description of the fix")
    file_path: str | None = Field(None, description="File to modify")
    code_change: str | None = Field(None, description="Code change (diff or full replacement)")
    change_type: str = Field("modify", description="Type of change: add, modify, delete")
    reasoning: str = Field(..., description="Reasoning behind this fix")


class AnalysisResult(BaseModel):
    """Complete analysis result for an error."""
    root_cause: RootCause
    context: ErrorContext
    suggested_fixes: list[SuggestedFix] = Field(default_factory=list)
    alternative_approaches: list[str] = Field(default_factory=list, description="Alternative approaches to consider")
    prevention_tips: list[str] = Field(default_factory=list, description="Tips to prevent similar errors")
    additional_notes: str | None = Field(None, description="Any additional notes")
