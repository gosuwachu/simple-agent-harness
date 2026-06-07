# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A minimal (~2,000-line) Python reference implementation of a coding-agent harness — a stripped-down clone of `pi`. It runs the classic loop **prompt → LLM → tool calls → results → repeat** against [OpenRouter](https://openrouter.ai), with pi-compatible file/shell tools. Clarity is the explicit goal: no streaming, sessions, extensions, or auto-compaction.

## Commands

```bash
# Setup (creates venv, installs editable, copies .env.example)
./setup.sh
# or manually:
python -m venv venv && source venv/bin/activate && pip install -e .

# Run a single prompt
python -m src.main run "List all Python files"

# Interactive mode (type 'exit'/'quit' to stop)
python -m src.main interactive

# Options for both subcommands:
#   --cwd/-c  working dir the agent operates in
#   --model/-m  OpenRouter model id (e.g. anthropic/claude-3.5-sonnet)
#   --system-prompt/-s  override built-in system prompt

# Tests / demos (these are scripts, not a pytest suite — they make real LLM calls)
python test_agent.py    # quick smoke test
python demo.py          # interactive demo
```

There is no lint or test framework configured. `test_agent.py`/`demo.py` are ad-hoc scripts requiring a valid `OPENROUTER_API_KEY`.

## Configuration

`OPENROUTER_API_KEY` is **required** — `Config.__init__` raises `ValueError` on startup if it's missing (see `src/config.py:154`). Set it in `.env` (copy from `.env.example`). Optional: `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`. Default model is `nvidia/nemotron-3-ultra-550b-a55b:free`. Requires Python ≥ 3.10.

## Architecture

The data flow is a single loop in `src/agent.py` (`Agent.run`):

1. `messages` seeded with system + user prompt.
2. Loop up to `config.max_turns` (50): call `OpenRouterClient.chat(messages, tool_schemas)`, append the assistant message.
3. Extract tool calls; if none, return the assistant content (done).
4. Execute each tool call **sequentially**, append each result as a `{"role": "tool", ...}` message, loop again.

Key seams to understand before editing:

- **Tool schemas are decoupled from tool implementations.** `src/config.py` holds `TOOL_SCHEMAS` (the OpenAI function-calling JSON sent to the model) as a hand-written list. `src/tools/` holds the actual `BaseTool` subclasses, registered by name in `src/tools/__init__.py` (`TOOL_CLASSES`). **Adding or changing a tool means editing both places** — the schema in `config.py` and the class + registry entry in `tools/`. The two are matched only by string name; nothing enforces they agree.

- **Every tool extends `BaseTool`** (`src/tools/base.py`) and returns a `ToolResult(content, is_error, details)`. The base class provides `resolve_path` (resolves relative to `cwd`) and `truncate_output` (caps output to 100KB / 1000 lines, appends a truncation notice). All tools are `async` and operate relative to the agent's `cwd`.

- **`execute_tool`** (`src/tools/__init__.py`) is the single dispatch point — it catches `TypeError` (bad arguments) and generic exceptions, converting them to error `ToolResult`s so a failing tool never crashes the loop.

- **`OpenRouterClient`** (`src/llm/openrouter.py`) is an httpx async wrapper exposing `chat()` plus `extract_message` / `extract_tool_calls` / `extract_content` helpers the agent uses to parse OpenAI-format responses.

- **System prompt** is built per-run in `src/system_prompt.py` (`build_system_prompt`) from tool descriptions + cwd + date, overridable via `--system-prompt`.

`grep` and `find` prefer the `rg`/`fd` binaries and fall back to pure-Python implementations if those aren't installed.

## Conventions

- Tools are intentionally kept **schema-compatible with pi** — same parameter names, types, and truncation limits (100KB / 1000 lines). Preserve this compatibility when modifying tools.
- `edit` uses exact-match `oldText`/`newText` replacement; each edit must match a unique non-overlapping region.
- The CLI prints tool calls and results truncated to 500 chars for readability; this is display-only and separate from the 100KB/1000-line tool-output truncation.
