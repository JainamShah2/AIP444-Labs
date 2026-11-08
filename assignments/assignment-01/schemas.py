from typing import Any

_FINDING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "path": {"type": "string"},
        "line": {"type": ["integer", "null"]},
        "severity": {"type": "string", "enum": ["info", "warn", "critical"]},
        "category": {"type": "string"},
        "issue": {"type": "string"},
    },
    "required": ["path", "line", "severity", "category", "issue"],
}

FINDINGS_RESPONSE_FORMAT: dict[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "code_review_findings",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "findings": {
                    "type": "array",
                    "items": _FINDING_SCHEMA,
                }
            },
            "required": ["findings"],
        },
    },
}

REVIEW_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read a repository file with line numbers. Use focused optional "
                "line bounds to inspect relevant surrounding context."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Repository-relative path to read.",
                    },
                    "start_line": {
                        "type": ["integer", "null"],
                        "description": "1-based first line, or null for line 1.",
                    },
                    "end_line": {
                        "type": ["integer", "null"],
                        "description": "1-based inclusive last line, or null.",
                    },
                },
                "required": ["file_path", "start_line", "end_line"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ripgrep",
            "description": (
                "Search repository text for a literal or regular-expression "
                "pattern, such as a symbol definition or its callers."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "search_pattern": {
                        "type": "string",
                        "description": "ripgrep pattern to search for.",
                    }
                },
                "required": ["search_pattern"],
            },
        },
    },
]
