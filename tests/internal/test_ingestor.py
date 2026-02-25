"""Tests for error ingestion service."""

import pytest

from evolve_engine.internal.ingestor import ErrorParser, ParsedError


class TestErrorParser:
    """Test error parsing functionality."""

    def test_parse_traceback(self):
        """Test parsing Python traceback."""
        tb = """
Traceback (most recent call last):
  File "/app/main.py", line 42, in process
    result = divide(a, b)
  File "/app/utils.py", line 10, in divide
    return x / y
ZeroDivisionError: division by zero
        """
        result = ErrorParser.parse(tb)
        assert result is not None
        assert result.error_type == "ZeroDivisionError"
        assert "division by zero" in result.error_message
        assert result.source_file == "/app/utils.py"
        assert result.source_line == 10

    def test_parse_json_error(self):
        """Test parsing JSON error."""
        json_error = """
        {
            "error_type": "ValidationError",
            "message": "Field 'name' is required",
            "file": "/app/models.py",
            "line": 25
        }
        """
        result = ErrorParser.parse(json_error)
        assert result is not None
        assert result.error_type == "ValidationError"
        assert "name" in result.error_message
        assert result.source_file == "/app/models.py"
        assert result.source_line == 25

    def test_parse_simple_message(self):
        """Test parsing simple error message."""
        message = "Something went wrong"
        result = ErrorParser.parse(message)
        assert result is not None
        assert result.error_type == "UnknownError"
        assert result.error_message == "Something went wrong"


class TestParsedError:
    """Test ParsedError dataclass."""

    def test_create_parsed_error(self):
        """Test creating a ParsedError."""
        error = ParsedError(
            error_type="ValueError",
            error_message="Invalid value",
            stack_trace="Traceback...",
            source_file="/app/test.py",
            source_line=42,
            context={"user_id": 123},
        )
        assert error.error_type == "ValueError"
        assert error.source_line == 42
