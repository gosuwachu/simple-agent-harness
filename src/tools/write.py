import aiofiles
import aiofiles.os
from pathlib import Path

from .base import BaseTool, ToolResult


class WriteTool(BaseTool):
    name = "write"
    description = "Write content to a file"

    async def execute(self, path: str, content: str) -> ToolResult:
        abs_path = self.resolve_path(path)

        try:
            # Create parent directories
            await aiofiles.os.makedirs(abs_path.parent, exist_ok=True)

            # Write file
            async with aiofiles.open(abs_path, "w", encoding="utf-8") as f:
                await f.write(content)

            return ToolResult(
                content=f"Successfully wrote {len(content)} bytes to {path}",
            )

        except Exception as e:
            return ToolResult(
                content=f"Error writing file: {str(e)}",
                is_error=True,
            )