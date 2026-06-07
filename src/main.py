import asyncio
import sys
from pathlib import Path
from typing import Optional

import typer

from .agent import Agent

app = typer.Typer(help="Simple agent harness with OpenRouter and pi-compatible tools")


@app.command()
def run(
    prompt: str = typer.Argument(..., help="The prompt to send to the agent"),
    cwd: Optional[Path] = typer.Option(None, "--cwd", "-c", help="Working directory (default: current directory)"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Model to use (default: anthropic/claude-3.5-sonnet)"),
    system_prompt: Optional[str] = typer.Option(None, "--system-prompt", "-s", help="Custom system prompt"),
):
    """Run the agent with a prompt."""
    # Update config if model specified
    if model:
        from .config import config
        config.model = model

    # Create agent
    agent = Agent(cwd=cwd, custom_prompt=system_prompt)

    # Run agent
    try:
        result = asyncio.run(agent.run(prompt))
        print(f"\n{'='*60}")
        print("Final Response:")
        print('='*60)
        print(result)
    except KeyboardInterrupt:
        print("\n[Interrupted by user]")
        sys.exit(1)
    except Exception as e:
        print(f"\n[Error]: {e}")
        sys.exit(1)


@app.command()
def interactive(
    cwd: Optional[Path] = typer.Option(None, "--cwd", "-c", help="Working directory (default: current directory)"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Model to use (default: anthropic/claude-3.5-sonnet)"),
    system_prompt: Optional[str] = typer.Option(None, "--system-prompt", "-s", help="Custom system prompt"),
):
    """Run the agent in interactive mode."""
    # Update config if model specified
    if model:
        from .config import config
        config.model = model

    # Create agent
    agent = Agent(cwd=cwd, custom_prompt=system_prompt)

    print("Simple Agent Harness - Interactive Mode")
    print("Type 'exit' or 'quit' to stop, Ctrl+C to interrupt")
    print("="*60)

    while True:
        try:
            prompt = input("\n[You]: ").strip()
            if not prompt:
                continue
            if prompt.lower() in ("exit", "quit"):
                print("\nGoodbye!")
                break

            result = asyncio.run(agent.run(prompt))
            print(f"\n{'='*60}")
            print("Final Response:")
            print('='*60)
            print(result)

        except KeyboardInterrupt:
            print("\n[Interrupted by user]")
            break
        except Exception as e:
            print(f"\n[Error]: {e}")
            continue


def main():
    app()


if __name__ == "__main__":
    main()