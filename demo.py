#!/usr/bin/env python3
"""Demo script showing the agent in action."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.agent import Agent


DEMO_PROMPTS = [
    "List all Python files in the src directory",
    "Read the README.md file and summarize it",
    "Create a new file called hello.py that prints 'Hello, World!'",
    "Find all files containing the word 'agent' in the src directory",
    "Execute 'echo $PWD' to show the current working directory",
]


async def run_demo():
    """Run through demo prompts."""
    print("Simple Agent Harness - Demo")
    print("="*60)
    
    agent = Agent()
    
    for i, prompt in enumerate(DEMO_PROMPTS, 1):
        print(f"\n{'='*60}")
        print(f"Demo {i}/{len(DEMO_PROMPTS)}: {prompt}")
        print('='*60)
        
        try:
            result = await agent.run(prompt)
            print(f"\n✓ Completed")
        except Exception as e:
            print(f"\n✗ Error: {e}")
        
        # Reset agent for next demo
        agent = Agent()
        
        if i < len(DEMO_PROMPTS):
            input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        asyncio.run(run_demo())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted")
        sys.exit(0)