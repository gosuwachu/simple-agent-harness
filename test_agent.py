#!/usr/bin/env python3
"""Quick test script for the agent."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agent import Agent


async def test_agent():
    """Test the agent with a simple prompt."""
    agent = Agent()
    
    # Test prompt
    prompt = "List the files in the current directory using the ls tool, then tell me how many Python files there are."
    
    print(f"Testing agent with prompt: {prompt}")
    print("="*60)
    
    result = await agent.run(prompt)
    
    print("\n" + "="*60)
    print("Test completed!")
    print(f"Final result: {result[:200]}...")


if __name__ == "__main__":
    try:
        asyncio.run(test_agent())
    except KeyboardInterrupt:
        print("\nTest interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\nTest failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)