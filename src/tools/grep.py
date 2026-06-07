import asyncio
import re
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult


class GrepTool(BaseTool):
    name = "grep"
    description = "Search file contents for a pattern"

    async def execute(
        self,
        pattern: str,
        path: str | None = None,
        glob: str | None = None,
        ignoreCase: bool = False,
        literal: bool = False,
        context: int = 0,
        limit: int = 100,
    ) -> ToolResult:
        search_path = self.resolve_path(path or ".")

        if not search_path.exists():
            return ToolResult(
                content=f"Error: Path not found: {path}",
                is_error=True,
            )

        try:
            # Try to use ripgrep (rg) if available
            rg_path = await self._find_rg()
            if rg_path:
                return await self._grep_with_rg(
                    rg_path, pattern, search_path, glob, ignoreCase, literal, context, limit
                )
            else:
                # Fallback to Python implementation
                return await self._grep_python(
                    pattern, search_path, glob, ignoreCase, literal, context, limit
                )

        except Exception as e:
            return ToolResult(
                content=f"Error searching: {str(e)}",
                is_error=True,
            )

    async def _find_rg(self) -> str | None:
        """Find ripgrep binary."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "which", "rg",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            if proc.returncode == 0:
                return stdout.decode().strip()
        except Exception:
            pass
        return None

    async def _grep_with_rg(
        self,
        rg_path: str,
        pattern: str,
        search_path: Path,
        glob: str | None,
        ignoreCase: bool,
        literal: bool,
        context: int,
        limit: int,
    ) -> ToolResult:
        """Use ripgrep for searching."""
        args = [rg_path, "--line-number", "--color=never", "--hidden"]

        if ignoreCase:
            args.append("--ignore-case")
        if literal:
            args.append("--fixed-strings")
        if glob:
            args.extend(["--glob", glob])
        if context > 0:
            args.extend(["--context", str(context)])

        args.extend(["--", pattern, str(search_path)])

        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await proc.communicate()
        output = stdout.decode("utf-8", errors="replace")

        if proc.returncode == 1 and not output:
            return ToolResult(content="No matches found")

        if proc.returncode not in (0, 1):
            return ToolResult(
                content=f"Error: {stderr.decode('utf-8', errors='replace')}",
                is_error=True,
            )

        # Count matches and truncate
        lines = output.split("\n")
        match_count = sum(1 for line in lines if line and not line.startswith("--"))

        truncated_output, truncation_details = self.truncate_output(output)

        notices = []
        if match_count >= limit:
            notices.append(f"{limit} matches limit reached")
        if truncation_details:
            notices.append(f"{truncation_details['max_bytes']} bytes limit reached")

        if notices:
            truncated_output += f"\n\n[Truncated: {', '.join(notices)}]"

        return ToolResult(
            content=truncated_output or "No matches found",
            details=truncation_details,
        )

    async def _grep_python(
        self,
        pattern: str,
        search_path: Path,
        glob: str | None,
        ignoreCase: bool,
        literal: bool,
        context: int,
        limit: int,
    ) -> ToolResult:
        """Fallback Python implementation."""
        # Compile pattern
        flags = re.IGNORECASE if ignoreCase else 0
        if literal:
            pattern = re.escape(pattern)
        try:
            regex = re.compile(pattern, flags)
        except re.error as e:
            return ToolResult(
                content=f"Error: Invalid regex pattern: {e}",
                is_error=True,
            )

        # Find files to search
        if search_path.is_file():
            files = [search_path]
        else:
            files = []
            glob_pattern = glob or "**/*"
            for f in search_path.glob(glob_pattern):
                if f.is_file() and not self._should_ignore(f):
                    files.append(f)

        # Search files
        matches = []
        for file_path in files:
            try:
                async with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()

                for i, line in enumerate(lines):
                    if regex.search(line):
                        rel_path = file_path.relative_to(self.cwd) if file_path.is_relative_to(self.cwd) else file_path
                        match_line = f"{rel_path}:{i + 1}: {line.rstrip()}"

                        # Add context lines
                        if context > 0:
                            context_lines = []
                            for j in range(max(0, i - context), min(len(lines), i + context + 1)):
                                if j != i:
                                    context_lines.append(f"{rel_path}-{j + 1}- {lines[j].rstrip()}")
                            match_line = "\n".join(context_lines + [match_line])

                        matches.append(match_line)
                        if len(matches) >= limit:
                            break
            except Exception:
                continue

            if len(matches) >= limit:
                break

        if not matches:
            return ToolResult(content="No matches found")

        output = "\n".join(matches)
        truncated_output, truncation_details = self.truncate_output(output)

        return ToolResult(
            content=truncated_output,
            details=truncation_details,
        )

    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored (basic .gitignore-like filtering)."""
        parts = path.parts
        ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
        return any(part in ignore_dirs for part in parts)