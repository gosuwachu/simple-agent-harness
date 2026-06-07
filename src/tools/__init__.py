from pathlib import Path
from typing import Any

from .base import BaseTool, ToolResult
from .read import ReadTool
from .write import WriteTool
from .edit import EditTool
from .bash import BashTool
from .grep import GrepTool
from .find import FindTool
from .ls import LsTool


TOOL_CLASSES: dict[str, type[BaseTool]] = {
    "read": ReadTool,
    "write": WriteTool,
    "edit": EditTool,
    "bash": BashTool,
    "grep": GrepTool,
    "find": FindTool,
    "ls": LsTool,
}


def create_tools(cwd: Path) -> dict[str, BaseTool]:
    """Create instances of all tools."""
    return {name: cls(cwd) for name, cls in TOOL_CLASSES.items()}


async def execute_tool(tools: dict[str, BaseTool], name: str, arguments: dict[str, Any]) -> ToolResult:
    """Execute a tool by name with given arguments."""
    if name not in tools:
        return ToolResult(
            content=f"Error: Unknown tool: {name}",
            is_error=True,
        )

    tool = tools[name]
    try:
        return await tool.execute(**arguments)
    except TypeError as e:
        return ToolResult(
            content=f"Error: Invalid arguments for tool {name}: {e}",
            is_error=True,
        )
    except Exception as e:
        return ToolResult(
            content=f"Error executing tool {name}: {e}",
            is_error=True,
        )


__all__ = [
    "BaseTool",
    "ToolResult",
    "ReadTool",
    "WriteTool",
    "EditTool",
    "BashTool",
    "GrepTool",
    "FindTool",
    "LsTool",
    "TOOL_CLASSES",
    "create_tools",
    "execute_tool",
]