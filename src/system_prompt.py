from datetime import datetime
from pathlib import Path

from .config import TOOL_SCHEMAS


def build_system_prompt(cwd: Path, custom_prompt: str | None = None) -> str:
    """Build the system prompt for the agent."""
    date = datetime.now().strftime("%Y-%m-%d")
    prompt_cwd = str(cwd).replace("\\", "/")

    if custom_prompt:
        prompt = custom_prompt
        prompt += f"\nCurrent date: {date}"
        prompt += f"\nCurrent working directory: {prompt_cwd}"
        return prompt

    # Build tools list
    tools_list = "\n".join(f"- {schema.name}: {schema.description.split('.')[0]}" for schema in TOOL_SCHEMAS)

    # Build guidelines
    guidelines = """- Use read to examine files instead of cat or sed
- Use edit for precise changes (edits[].oldText must match exactly)
- When changing multiple separate locations in one file, use one edit call with multiple entries in edits[] instead of multiple edit calls
- Each edits[].oldText is matched against the original file, not after earlier edits are applied
- Keep edits[].oldText as small as possible while still being unique in the file
- Use write only for new files or complete rewrites
- Be concise in your responses
- Show file paths clearly when working with files"""

    prompt = f"""You are an expert coding assistant. You help users by reading files, executing commands, editing code, and writing new files.

Available tools:
{tools_list}

In addition to the tools above, you may have access to other custom tools depending on the project.

Guidelines:
{guidelines}

Current date: {date}
Current working directory: {prompt_cwd}"""

    return prompt