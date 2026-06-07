import aiofiles
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult


class EditTool(BaseTool):
    name = "edit"
    description = "Edit a file using exact text replacement"

    async def execute(self, path: str, edits: list[dict[str, str]]) -> ToolResult:
        abs_path = self.resolve_path(path)

        if not edits:
            return ToolResult(
                content="Error: edits must contain at least one replacement",
                is_error=True,
            )

        try:
            # Check if file exists
            if not abs_path.exists():
                return ToolResult(
                    content=f"Error: File not found: {path}",
                    is_error=True,
                )

            # Read file
            async with aiofiles.open(abs_path, "r", encoding="utf-8") as f:
                content = await f.read()

            # Normalize line endings
            original_ending = "\r\n" if "\r\n" in content else "\n"
            normalized = content.replace("\r\n", "\n").replace("\r", "\n")

            # Apply all edits against original content
            new_content = normalized
            applied_edits = 0

            for edit in edits:
                old_text = edit["oldText"]
                new_text = edit["newText"]

                if old_text not in new_content:
                    return ToolResult(
                        content=f"Error: Could not find exact match for oldText in file: {path}",
                        is_error=True,
                    )

                # Count occurrences to ensure uniqueness
                count = new_content.count(old_text)
                if count > 1:
                    return ToolResult(
                        content=f"Error: oldText matches {count} locations in file. Must be unique: {path}",
                        is_error=True,
                    )

                new_content = new_content.replace(old_text, new_text)
                applied_edits += 1

            # Restore line endings
            final_content = new_content.replace("\n", original_ending)

            # Write file
            async with aiofiles.open(abs_path, "w", encoding="utf-8") as f:
                await f.write(final_content)

            # Generate simple diff
            diff = self._generate_diff(normalized, new_content, path)

            return ToolResult(
                content=f"Successfully replaced {applied_edits} block(s) in {path}.\n\n{diff}",
                details={"diff": diff, "applied_edits": applied_edits},
            )

        except UnicodeDecodeError:
            return ToolResult(
                content=f"Error: Cannot edit binary file: {path}",
                is_error=True,
            )
        except Exception as e:
            return ToolResult(
                content=f"Error editing file: {str(e)}",
                is_error=True,
            )

    def _generate_diff(self, old: str, new: str, path: str) -> str:
        """Generate a simple unified diff."""
        import difflib

        old_lines = old.split("\n")
        new_lines = new.split("\n")

        diff = difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{path}", tofile=f"b/{path}", lineterm="")
        return "\n".join(diff)