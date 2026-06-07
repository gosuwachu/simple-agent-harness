import asyncio
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult


class FindTool(BaseTool):
    name = "find"
    description = "Search for files by glob pattern"

    async def execute(
        self,
        pattern: str,
        path: str | None = None,
        limit: int = 1000,
    ) -> ToolResult:
        search_path = self.resolve_path(path or ".")

        if not search_path.exists():
            return ToolResult(
                content=f"Error: Path not found: {path}",
                is_error=True,
            )

        if not search_path.is_dir():
            return ToolResult(
                content=f"Error: Not a directory: {path}",
                is_error=True,
            )

        try:
            # Try to use fd if available
            fd_path = await self._find_fd()
            if fd_path:
                return await self._find_with_fd(fd_path, pattern, search_path, limit)
            else:
                # Fallback to Python glob
                return await self._find_python(pattern, search_path, limit)

        except Exception as e:
            return ToolResult(
                content=f"Error searching: {str(e)}",
                is_error=True,
            )

    async def _find_fd(self) -> str | None:
        """Find fd binary."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "which", "fd",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            if proc.returncode == 0:
                return stdout.decode().strip()
        except Exception:
            pass
        return None

    async def _find_with_fd(
        self,
        fd_path: str,
        pattern: str,
        search_path: Path,
        limit: int,
    ) -> ToolResult:
        """Use fd for file searching."""
        args = [
            fd_path,
            "--glob",
            "--color=never",
            "--hidden",
            "--no-require-git",
            "--max-results",
            str(limit),
            "--",
            pattern,
            str(search_path),
        ]

        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await proc.communicate()
        output = stdout.decode("utf-8", errors="replace")

        if proc.returncode != 0 and not output:
            return ToolResult(content="No files found matching pattern")

        # Make paths relative to search path
        lines = output.strip().split("\n")
        relative_lines = []
        for line in lines:
            if not line:
                continue
            try:
                abs_path = Path(line)
                if abs_path.is_relative_to(search_path):
                    rel_path = abs_path.relative_to(search_path)
                    relative_lines.append(str(rel_path))
                else:
                    relative_lines.append(line)
            except Exception:
                relative_lines.append(line)

        if not relative_lines:
            return ToolResult(content="No files found matching pattern")

        result = "\n".join(relative_lines)
        truncated_output, truncation_details = self.truncate_output(result)

        notices = []
        if len(relative_lines) >= limit:
            notices.append(f"{limit} results limit reached")
        if truncation_details:
            notices.append(f"{truncation_details['max_bytes']} bytes limit reached")

        if notices:
            truncated_output += f"\n\n[Truncated: {', '.join(notices)}]"

        return ToolResult(
            content=truncated_output,
            details=truncation_details,
        )

    async def _find_python(
        self,
        pattern: str,
        search_path: Path,
        limit: int,
    ) -> ToolResult:
        """Fallback Python glob implementation."""
        matches = []

        # Handle ** patterns
        if "**" in pattern:
            glob_pattern = pattern
        else:
            glob_pattern = f"**/{pattern}"

        for file_path in search_path.glob(glob_pattern):
            if self._should_ignore(file_path):
                continue

            if file_path.is_file():
                try:
                    rel_path = file_path.relative_to(search_path)
                    matches.append(str(rel_path))
                except ValueError:
                    matches.append(str(file_path))

            if len(matches) >= limit:
                break

        if not matches:
            return ToolResult(content="No files found matching pattern")

        # Sort alphabetically
        matches.sort()

        result = "\n".join(matches)
        truncated_output, truncation_details = self.truncate_output(result)

        notices = []
        if len(matches) >= limit:
            notices.append(f"{limit} results limit reached")
        if truncation_details:
            notices.append(f"{truncation_details['max_bytes']} bytes limit reached")

        if notices:
            truncated_output += f"\n\n[Truncated: {', '.join(notices)}]"

        return ToolResult(
            content=truncated_output,
            details=truncation_details,
        )

    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored."""
        parts = path.parts
        ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
        return any(part in ignore_dirs for part in parts)