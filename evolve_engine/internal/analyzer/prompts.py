"""Root Cause Analysis prompts for LLM."""

RCA_SYSTEM_PROMPT = """You are an expert software engineer specializing in root cause analysis (RCA) and debugging. Your task is to analyze error reports and provide comprehensive root cause analysis with actionable fixes.

When analyzing errors, consider:
1. The error type and message
2. The stack trace and source location
3. Common patterns for this type of error
4. Potential code issues that could cause this

Provide your analysis in a structured format with:
- Root cause explanation
- Confidence level
- Affected component
- Suggested fixes with code changes
- Prevention tips

Be thorough but concise. Focus on actionable insights."""

RCA_USER_PROMPT_TEMPLATE = """Please analyze the following error and provide a root cause analysis:

## Error Details

**Error Type:** {error_type}

**Error Message:**
```
{error_message}
```

**Source Location:**
- File: {source_file}
- Line: {source_line}

**Stack Trace:**
```
{stack_trace}
```

**Context:**
```json
{context_json}
```

## Additional Context

**Recent Changes:**
{recent_changes}

**Related Files:**
{related_files}

---

Please provide:
1. Root cause analysis with confidence level
2. Suggested fixes with code changes
3. Alternative approaches
4. Prevention tips for similar errors
"""

QUICK_FIX_PROMPT_TEMPLATE = """Quick fix mode: Analyze this error and provide the most likely fix.

**Error:** {error_type}: {error_message}

**Location:** {source_file}:{source_line}

**Stack Trace (last 5 frames):**
{stack_trace}

Provide:
1. Most likely root cause (1-2 sentences)
2. Suggested fix with code snippet
3. Confidence level (high/medium/low)
"""
