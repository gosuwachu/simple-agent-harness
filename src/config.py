import os
from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class ToolSchema(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]


TOOL_SCHEMAS: list[ToolSchema] = [
    ToolSchema(
        name="read",
        description="Read the contents of a file. Supports text files. Output is truncated to 1000 lines or 100KB (whichever is hit first). Use offset/limit for large files.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to read (relative or absolute)"},
                "offset": {"type": "integer", "description": "Line number to start reading from (1-indexed)"},
                "limit": {"type": "integer", "description": "Maximum number of lines to read"},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="write",
        description="Write content to a file. Creates the file if it doesn't exist, overwrites if it does. Automatically creates parent directories.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to write (relative or absolute)"},
                "content": {"type": "string", "description": "Content to write to the file"},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="edit",
        description="Edit a single file using exact text replacement. Every edits[].oldText must match a unique, non-overlapping region of the original file. If two changes affect the same block or nearby lines, merge them into one edit instead of emitting overlapping edits.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to edit (relative or absolute)"},
                "edits": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "oldText": {"type": "string", "description": "Exact text for one targeted replacement"},
                            "newText": {"type": "string", "description": "Replacement text for this targeted edit"},
                        },
                        "required": ["oldText", "newText"],
                        "additionalProperties": False,
                    },
                    "minItems": 1,
                    "description": "One or more targeted replacements. Each edit is matched against the original file.",
                },
            },
            "required": ["path", "edits"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="bash",
        description="Execute a bash command in the current working directory. Returns stdout and stderr. Output is truncated to last 1000 lines or 100KB (whichever is hit first). If truncated, full output is saved to a temp file. Optionally provide a timeout in seconds.",
        parameters={
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Bash command to execute"},
                "timeout": {"type": "integer", "description": "Timeout in seconds (optional, no default timeout)"},
            },
            "required": ["command"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="grep",
        description="Search file contents for a pattern. Returns matching lines with file paths and line numbers. Respects .gitignore. Output is truncated to 100 matches or 100KB (whichever is hit first). Long lines are truncated to 2000 chars.",
        parameters={
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Search pattern (regex or literal string)"},
                "path": {"type": "string", "description": "Directory or file to search (default: current directory)"},
                "glob": {"type": "string", "description": "Filter files by glob pattern, e.g. '*.ts' or '**/*.spec.ts'"},
                "ignoreCase": {"type": "boolean", "description": "Case-insensitive search (default: false)"},
                "literal": {"type": "boolean", "description": "Treat pattern as literal string instead of regex (default: false)"},
                "context": {"type": "integer", "description": "Number of lines to show before and after each match (default: 0)"},
                "limit": {"type": "integer", "description": "Maximum number of matches to return (default: 100)"},
            },
            "required": ["pattern"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="find",
        description="Search for files by glob pattern. Returns matching file paths relative to the search directory. Respects .gitignore. Output is truncated to 1000 results or 100KB (whichever is hit first).",
        parameters={
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Glob pattern to match files, e.g. '*.ts', '**/*.json', or 'src/**/*.spec.ts'"},
                "path": {"type": "string", "description": "Directory to search in (default: current directory)"},
                "limit": {"type": "integer", "description": "Maximum number of results (default: 1000)"},
            },
            "required": ["pattern"],
            "additionalProperties": False,
        },
    ),
    ToolSchema(
        name="ls",
        description="List directory contents. Returns entries sorted alphabetically, with '/' suffix for directories. Includes dotfiles. Output is truncated to 500 entries or 100KB (whichever is hit first).",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory to list (default: current directory)"},
                "limit": {"type": "integer", "description": "Maximum number of entries to return (default: 500)"},
            },
            "additionalProperties": False,
        },
    ),
]


def get_tool_schemas_openai_format() -> list[dict[str, Any]]:
    """Convert tool schemas to OpenAI function calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": schema.name,
                "description": schema.description,
                "parameters": schema.parameters,
            },
        }
        for schema in TOOL_SCHEMAS
    ]


class Config(BaseModel):
    openrouter_api_key: str = Field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY", ""))
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    cwd: Path = Field(default_factory=Path.cwd)
    max_turns: int = 50
    truncation_limit_bytes: int = 100 * 1024  # 100KB
    truncation_limit_lines: int = 1000

    def __init__(self, **data):
        super().__init__(**data)
        if not self.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY not set in .env or environment")


config = Config()