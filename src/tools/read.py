import aiofiles
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult


class ReadTool(BaseTool):
    name = "read"
    description = "Read the contents of a file"

    async def execute(self, path: str, offset: int | None = None, limit: int | None = None) -> ToolResult:
        abs_path = self.resolve_path(path)

        try:
            # Check if file exists
            if not abs_path.exists():
                return ToolResult(
                    content=f"Error: File not found: {path}",
                    is_error=True,
                )

            if not abs_path.is_file():
                return ToolResult(
                    content=f"Error: Not a file: {path}",
                    is_error=True,
                )

            # Read file
            async with aiofiles.open(abs_path, "r", encoding="utf-8") as f:
                content = await f.read()

            lines = content.split("\n")
            total_lines = len(lines)

            # Apply offset (1-indexed)
            start_line = 0
            if offset is not None:
                start_line = max(0, offset - 1)
                if start_line >= total_lines:
                    return ToolResult(
                        content=f"Error: Offset {offset} is beyond end of file ({total_lines} lines total)",
                        is_error=True,
                    )

            # Apply limit
            if limit is not None:
                end_line = min(start_line + limit, total_lines)
                selected_lines = lines[start_line:end_line]
                user_limited = True
            else:
                selected_lines = lines[start_line:]
                user_limited = False

            selected_content = "\n".join(selected_lines)

            # Truncate if needed
            truncated_content, truncation_details = self.truncate_output(selected_content)

            # Add continuation notice if there's more content
            if not user_limited and truncation_details is None and (start_line + len(selected_lines)) < total_lines:
                next_offset = start_line + len(selected_lines) + 1
                truncated_content += f"\n\n[{total_lines - (start_line + len(selected_lines))} more lines in file. Use offset={next_offset} to continue.]"

            # Add line range info
            start_display = start_line + 1
            end_display = start_line + len(selected_lines)
            if total_lines > 0:
                prefix = f"[Lines {start_display}-{end_display} of {total_lines}]\n"
                truncated_content = prefix + truncated_content

            return ToolResult(
                content=truncated_content,
                details=truncation_details,
            )

        except UnicodeDecodeError:
            return ToolResult(
                content=f"Error: Cannot read binary file as text: {path}",
                is_error=True,
            )
        except Exception as e:
            return ToolResult(
                content=f"Error reading file: {str(e)}",
                is_error=True,
            )