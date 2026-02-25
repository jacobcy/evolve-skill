"""Tests for root cause analyzer."""

import pytest

from evolve_engine.internal.analyzer.models import (
    AnalysisResult,
    ErrorContext,
    RootCause,
    SuggestedFix,
)


class TestRootCauseModel:
    """Test RootCause model."""

    def test_create_root_cause(self):
        """Test creating a root cause."""
        root_cause = RootCause(
            error_type="ValueError",
            error_message="Invalid input",
            root_cause="Input validation failed due to missing field",
            confidence=0.85,
            affected_component="input_validator",
        )

        assert root_cause.error_type == "ValueError"
        assert root_cause.confidence == 0.85
        assert root_cause.affected_component == "input_validator"

    def test_root_cause_confidence_range(self):
        """Test that confidence must be between 0 and 1."""
        # Valid values should work
        RootCause(
            error_type="Test",
            error_message="Test",
            root_cause="Test",
            confidence=0.5,
        )

        # Values outside range should raise validation error
        with pytest.raises(ValueError):
            RootCause(
                error_type="Test",
                error_message="Test",
                root_cause="Test",
                confidence=1.5,
            )


class TestSuggestedFixModel:
    """Test SuggestedFix model."""

    def test_create_suggested_fix(self):
        """Test creating a suggested fix."""
        fix = SuggestedFix(
            description="Add input validation",
            file_path="src/validator.py",
            code_change="def validate(input): pass",
            change_type="add",
            reasoning="Prevents invalid input from causing errors",
        )

        assert fix.description == "Add input validation"
        assert fix.file_path == "src/validator.py"
        assert fix.change_type == "add"


class TestErrorContextModel:
    """Test ErrorContext model."""

    def test_create_error_context(self):
        """Test creating error context."""
        context = ErrorContext(
            code_snippet="def foo(): pass",
            related_files=["file1.py", "file2.py"],
            recent_changes=["Changed foo() signature"],
        )

        assert context.code_snippet == "def foo(): pass"
        assert len(context.related_files) == 2
        assert len(context.recent_changes) == 1

    def test_default_error_context(self):
        """Test error context with defaults."""
        context = ErrorContext()

        assert context.code_snippet is None
        assert context.related_files == []
        assert context.recent_changes == []


class TestAnalysisResultModel:
    """Test AnalysisResult model."""

    def test_create_analysis_result(self):
        """Test creating analysis result."""
        root_cause = RootCause(
            error_type="ValueError",
            error_message="Invalid input",
            root_cause="Input validation failed",
            confidence=0.9,
        )

        context = ErrorContext(
            code_snippet="def foo(): pass",
            related_files=["file1.py"],
        )

        fix = SuggestedFix(
            description="Add validation",
            reasoning="Prevents errors",
        )

        result = AnalysisResult(
            root_cause=root_cause,
            context=context,
            suggested_fixes=[fix],
            alternative_approaches=["Use try/except"],
            prevention_tips=["Validate all inputs"],
            additional_notes="This is a common error",
        )

        assert result.root_cause.error_type == "ValueError"
        assert len(result.suggested_fixes) == 1
        assert len(result.alternative_approaches) == 1
        assert len(result.prevention_tips) == 1
