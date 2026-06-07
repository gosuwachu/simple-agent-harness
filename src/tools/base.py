from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ToolResult:
    content: str
    is_error: bool = False
    details: dict[str, Any] | None = None


class BaseTool(ABC):
    name: str
    description: str

    def __init__(self, cwd: Path):
        self.cwd = cwd

    def resolve_path(self, path: str) -> Path:
        """Resolve a path relative to cwd."""
        p = Path(path)
        if not p.is_absolute():
            p = self.cwd / p
        return p.resolve()

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        pass

    def truncate_output(self, text: str, max_bytes: int = 100_000, max_lines: int = 1000) -> tuple[str, dict[str, Any] | None]:
        """Truncate output to byte and line limits. Returns (truncated_text, truncation_details)."""
        lines = text.split("\n")
        total_lines = len(lines)
        total_bytes = len(text.encode("utf-8"))

        if total_lines <= max_lines and total_bytes <= max_bytes:
            return text, None

        # Truncate by lines first
        if total_lines > max_lines:
            lines = lines[-max_lines:]
            text = "\n".join(lines)
            total_bytes = len(text.encode("utf-8"))

        # Then truncate by bytes if still over
        if total_bytes > max_bytes:
            # Binary search for the right number of lines
            left, right = 0, len(lines)
            while left < right:
                mid = (left + right + 1) // 2
                candidate = "\n".join(lines[-mid:])
                if len(candidate.encode("utf-8")) <= max_bytes:
                    left = mid
                else:
                    right = mid - 1

            if left > 0:
                lines = lines[-left:]
                text = "\n".join(lines)
            else:
                # Even one line is too long, truncate the line
                text = text[:max_bytes]

        truncated_lines = len(lines)
        truncated_bytes = len(text.encode("utf-8"))

        details = {
            "truncated": True,
            "original_lines": total_lines,
            "original_bytes": total_bytes,
            "output_lines": truncated_lines,
            "output_bytes": truncated_bytes,
            "max_lines": max_lines,
            "max_bytes": max_bytes,
        }

        notice = f"\n\n[Truncated: showing last {truncated_lines} of {total_lines} lines ({truncated_bytes} of {total_bytes} bytes)]"
        text += notice

        return text, details