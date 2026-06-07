import json
from pathlib import Path
from typing import Any

from .config import config, get_tool_schemas_openai_format
from .llm import OpenRouterClient
from .system_prompt import build_system_prompt
from .tools import create_tools, execute_tool


class Agent:
    """Simple agent that loops until no more tool calls."""

    def __init__(self, cwd: Path | None = None, custom_prompt: str | None = None):
        self.cwd = cwd or config.cwd
        self.system_prompt = build_system_prompt(self.cwd, custom_prompt)
        self.tools = create_tools(self.cwd)
        self.tool_schemas = get_tool_schemas_openai_format()
        self.llm = OpenRouterClient()
        self.messages: list[dict[str, Any]] = []
        self.turn_count = 0

    async def run(self, prompt: str) -> str:
        """Run the agent with a user prompt. Returns the final assistant response."""
        # Initialize messages
        self.messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt},
        ]

        while self.turn_count < config.max_turns:
            self.turn_count += 1

            # Call LLM
            response = await self.llm.chat(self.messages, self.tool_schemas)
            message = self.llm.extract_message(response)
            self.messages.append(message)

            # Extract tool calls
            tool_calls = self.llm.extract_tool_calls(message)
            content = self.llm.extract_content(message)

            # Print content if present
            if content:
                print(f"\n[Assistant]: {content}")

            # If no tool calls, we're done
            if not tool_calls:
                return content

            # Execute tool calls
            for tool_call in tool_calls:
                tool_name = tool_call["function"]["name"]
                tool_id = tool_call["id"]

                try:
                    arguments = json.loads(tool_call["function"]["arguments"])
                except json.JSONDecodeError as e:
                    arguments = {}
                    print(f"\n[Tool Error]: Failed to parse arguments for {tool_name}: {e}")

                print(f"\n[Tool Call]: {tool_name}({json.dumps(arguments, indent=2)})")

                # Execute tool
                result = await execute_tool(self.tools, tool_name, arguments)

                print(f"[Tool Result]: {result.content[:500]}{'...' if len(result.content) > 500 else ''}")

                # Add tool result to messages
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_id,
                    "content": result.content,
                })

        # Max turns reached
        return f"[Agent stopped after {config.max_turns} turns]"