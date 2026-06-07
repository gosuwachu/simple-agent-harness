import httpx
from typing import Any

from ..config import config


class OpenRouterClient:
    """OpenAI-compatible client for OpenRouter API."""

    def __init__(self):
        self.base_url = config.openrouter_base_url
        self.api_key = config.openrouter_api_key
        self.model = config.model

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Send a chat completion request to OpenRouter."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/simple-agent-harness",
            "X-Title": "Simple Agent Harness",
        }

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )

            if response.status_code != 200:
                raise Exception(f"OpenRouter API error: {response.status_code} - {response.text}")

            return response.json()

    def extract_message(self, response: dict[str, Any]) -> dict[str, Any]:
        """Extract the assistant message from the API response."""
        return response["choices"][0]["message"]

    def extract_tool_calls(self, message: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract tool calls from a message, if any."""
        return message.get("tool_calls", [])

    def extract_content(self, message: dict[str, Any]) -> str:
        """Extract text content from a message."""
        return message.get("content", "") or ""