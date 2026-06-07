import asyncio
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult


class LsTool(BaseTool):
    name = "ls"
    description = "List directory contents"

    async def execute(
        self,
        path: str | None = None,
        limit: int = 500,
    ) -> ToolResult:
        dir_path = self.resolve_path(path or ".")

        if not dir_path.exists():
            return ToolResult(
                content=f"Error: Path not found: {path}",
                is_error=True,
            )

        if not dir_path.is_dir():
            return ToolResult(
                content=f"Error: Not a directory: {path}",
                is_error=True,
            )

        try:
            entries = []
            limit_reached = False

            for entry in dir_path.iterdir():
                if len(entries) >= limit:
                    limit_reached = True
                    break

                try:
                    if entry.is_dir():
                        entries.append(entry.name + "/")
                    else:
                        entries.append(entry.name)
                except PermissionError:
                    entries.append(entry.name + " (permission denied)")

            if not entries:
                return ToolResult(content="(empty directory)")

            # Sort alphabetically
            entries.sort(key=str.lower)

            result = "\n".join(entries)
            truncated_output, truncation_details = self.truncate_output(result)

            notices = []
            if limit_reached:
                notices.append(f"{limit} entries limit reached")
            if truncation_details:
                notices.append(f"{truncation_details['max_bytes']} bytes limit reached")

            if notices:
                truncated_output += f"\n\n[Truncated: {', '.join(notices)}]"

            return ToolResult(
                content=truncated_output,
                details=truncation_details,
            )

        except Exception as e:
            return ToolResult(
                content=f"Error listing directory: {str(e)}",
                is_error=True,
            )