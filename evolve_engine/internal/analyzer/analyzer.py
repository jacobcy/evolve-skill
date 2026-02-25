"""Root Cause Analyzer - LLM-powered error analysis."""

import json
from typing import Any

from evolve_engine.pkg.llm import LLMClientFactory, LLMConfig, LLMMessage
from evolve_engine.pkg.logger import get_logger
from evolve_engine.internal.analyzer.models import (
    AnalysisResult,
    ErrorContext,
    RootCause,
    SuggestedFix,
)
from evolve_engine.internal.analyzer.prompts import (
    RCA_SYSTEM_PROMPT,
    RCA_USER_PROMPT_TEMPLATE,
    QUICK_FIX_PROMPT_TEMPLATE,
)
from evolve_engine.internal.ingestor import ParsedError

logger = get_logger(__name__)


class RootCauseAnalyzer:
    """Analyze errors using LLM to identify root causes and suggest fixes."""

    def __init__(self, llm_config: LLMConfig | None = None):
        """Initialize the analyzer.

        Args:
            llm_config: LLM configuration. If None, uses default Anthropic config
                        with ANTHROPIC_API_KEY from environment.
        """
        if llm_config is None:
            import os
            api_key = os.environ.get("ANTHROPIC_API_KEY", "")
            llm_config = LLMConfig(
                provider="anthropic",
                api_key=api_key,
                model="claude-sonnet-4-6",
                temperature=0.1,
            )

        self.llm = LLMClientFactory.create(llm_config)
        logger.info("RootCauseAnalyzer initialized", provider=llm_config.provider)

    async def analyze(
        self,
        error: ParsedError,
        context: ErrorContext | None = None,
        quick_mode: bool = False,
    ) -> AnalysisResult | None:
        """Analyze an error and return root cause analysis.

        Args:
            error: The parsed error to analyze
            context: Additional context about the error
            quick_mode: If True, uses a shorter prompt for faster analysis

        Returns:
            AnalysisResult with root cause and suggested fixes, or None if analysis failed
        """
        try:
            if quick_mode:
                result = await self._quick_analysis(error)
            else:
                result = await self._full_analysis(error, context)

            logger.info(
                "Analysis completed",
                error_type=error.error_type,
                root_cause=result.root_cause.root_cause[:100] + "..." if len(result.root_cause.root_cause) > 100 else result.root_cause.root_cause,
                fixes_count=len(result.suggested_fixes),
            )
            return result

        except Exception as e:
            logger.error(
                "Analysis failed",
                error_type=error.error_type,
                error=str(e),
            )
            return None

    async def _full_analysis(
        self,
        error: ParsedError,
        context: ErrorContext | None,
    ) -> AnalysisResult:
        """Perform full root cause analysis."""
        context = context or ErrorContext()

        # Build the prompt
        user_prompt = RCA_USER_PROMPT_TEMPLATE.format(
            error_type=error.error_type,
            error_message=error.error_message,
            source_file=error.source_file or "Unknown",
            source_line=error.source_line or "Unknown",
            stack_trace=error.stack_trace or "No stack trace available",
            context_json=json.dumps(error.context, indent=2) if error.context else "{}",
            recent_changes="\n".join(f"- {c}" for c in context.recent_changes) or "None",
            related_files="\n".join(f"- {f}" for f in context.related_files) or "None",
        )

        # Call LLM
        messages = [
            LLMMessage(role="system", content=RCA_SYSTEM_PROMPT),
            LLMMessage(role="user", content=user_prompt),
        ]

        response = await self.llm.complete(messages, max_tokens=4096)

        # Parse the response into structured result
        # For now, create a basic result from the LLM response
        # In production, you'd parse the structured output more carefully
        return self._parse_analysis_response(error, response.content)

    async def _quick_analysis(self, error: ParsedError) -> AnalysisResult:
        """Perform quick analysis for fast feedback."""
        # Get last 5 frames of stack trace
        stack_lines = (error.stack_trace or "").split("\n")[-10:] if error.stack_trace else []
        truncated_stack = "\n".join(stack_lines)

        user_prompt = QUICK_FIX_PROMPT_TEMPLATE.format(
            error_type=error.error_type,
            error_message=error.error_message,
            source_file=error.source_file or "Unknown",
            source_line=error.source_line or "Unknown",
            stack_trace=truncated_stack or "No stack trace",
        )

        messages = [
            LLMMessage(role="system", content=RCA_SYSTEM_PROMPT),
            LLMMessage(role="user", content=user_prompt),
        ]

        response = await self.llm.complete(messages, max_tokens=2048)
        return self._parse_analysis_response(error, response.content)

    def _parse_analysis_response(
        self,
        error: ParsedError,
        response_content: str,
    ) -> AnalysisResult:
        """Parse LLM response into structured AnalysisResult.

        This is a simplified parser. In production, you'd use structured output
        or more sophisticated parsing.
        """
        # For now, create a basic result
        # The LLM response is expected to contain:
        # - Root cause explanation
        # - Suggested fixes
        # - Prevention tips

        root_cause = RootCause(
            error_type=error.error_type,
            error_message=error.error_message,
            root_cause="See LLM response for details. " + response_content[:200] + "...",
            confidence=0.7,  # Default confidence
            affected_component=error.source_file,
        )

        # Try to extract suggested fixes from response
        suggested_fixes = []
        if "fix" in response_content.lower() or "solution" in response_content.lower():
            suggested_fixes.append(
                SuggestedFix(
                    description="Suggested fix from LLM analysis",
                    file_path=error.source_file,
                    reasoning="See full LLM response for details",
                )
            )

        context = ErrorContext(
            related_files=[error.source_file] if error.source_file else [],
        )

        return AnalysisResult(
            root_cause=root_cause,
            context=context,
            suggested_fixes=suggested_fixes,
            additional_notes=response_content,
        )
