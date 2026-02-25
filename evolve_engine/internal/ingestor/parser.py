"""Error log parsing utilities."""

import json
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class ParsedError:
    """Parsed error information."""
    error_type: str
    error_message: str
    stack_trace: str | None
    source_file: str | None
    source_line: int | None
    context: dict[str, Any]


class ErrorParser:
    """Parse various error formats."""

    @staticmethod
    def parse_traceback(tb_text: str) -> ParsedError | None:
        """Parse Python traceback text."""
        if not tb_text or "Traceback" not in tb_text:
            return None

        lines = tb_text.strip().split("\n")
        error_type = "UnknownError"
        error_message = "Unknown error"
        source_file = None
        source_line = None

        # Find the exception line (last line)
        if lines:
            last_line = lines[-1]
            if ":" in last_line:
                error_type, error_message = last_line.split(":", 1)
                error_type = error_type.strip()
                error_message = error_message.strip()

        # Find the last file location in traceback
        for line in reversed(lines[:-1]):
            match = re.search(r'File "([^"]+)", line (\d+)', line)
            if match:
                source_file = match.group(1)
                source_line = int(match.group(2))
                break

        return ParsedError(
            error_type=error_type,
            error_message=error_message,
            stack_trace=tb_text,
            source_file=source_file,
            source_line=source_line,
            context={},
        )

    @staticmethod
    def parse_json_error(json_text: str) -> ParsedError | None:
        """Parse JSON-formatted error."""
        try:
            data = json.loads(json_text)
            if not isinstance(data, dict):
                return None

            error_type = data.get("error_type", data.get("type", "UnknownError"))
            error_message = data.get("message", data.get("error", "Unknown error"))

            return ParsedError(
                error_type=error_type,
                error_message=error_message,
                stack_trace=data.get("stack_trace") or data.get("traceback"),
                source_file=data.get("source_file") or data.get("file"),
                source_line=data.get("source_line") or data.get("line"),
                context=data.get("context", {}),
            )
        except json.JSONDecodeError:
            return None

    @classmethod
    def parse(cls, error_text: str) -> ParsedError | None:
        """Auto-detect and parse error format."""
        # Try JSON first
        if error_text.strip().startswith("{"):
            result = cls.parse_json_error(error_text)
            if result:
                return result

        # Try traceback
        result = cls.parse_traceback(error_text)
        if result:
            return result

        # Fallback: treat as simple error message
        return ParsedError(
            error_type="UnknownError",
            error_message=error_text.strip(),
            stack_trace=None,
            source_file=None,
            source_line=None,
            context={},
        )
