# Simple Agent Harness

A minimal Python implementation of a coding-agent harness. It's a stripped-down clone of
[pi](https://github.com/) that runs the classic agent loop — **prompt → LLM → tool calls →
results → repeat** — using [OpenRouter](https://openrouter.ai) for model access and a set of
pi-compatible file/shell tools.

The goal is clarity: a small, readable reference (~2,000 lines) for how an agent harness actually
works, without the complexity of streaming, sessions, or extensions.

## Features

- **OpenRouter API** — one endpoint, many models (Claude, GPT, Gemini, open-weight models, …).
- **pi-compatible tools** — `read`, `write`, `edit`, `bash`, `grep`, `find`, `ls` with the same
  schemas and truncation limits as pi.
- **Simple agent loop** — an easy-to-follow `while` loop in `src/agent.py`.
- **Minimal output** — prints tool calls, truncated results, and the final response. No streaming.

## Installation

```bash
# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install (editable)
pip install -e .
```

Requires Python ≥ 3.10. Dependencies: `httpx`, `python-dotenv`, `pydantic`, `aiofiles`, `typer`.

## Configuration

```bash
cp .env.example .env
```

Then set your key in `.env`:

```
OPENROUTER_API_KEY=sk-or-v1-...
```

The key is required — the app raises an error on startup if it's missing. Optional `.env` settings
(`OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`) are documented in `.env.example`. The built-in default
model is `nvidia/nemotron-3-ultra-550b-a55b:free`; override it per run with `--model`.

## Usage

### Single prompt

```bash
python -m src.main run "List all Python files in the current directory"
```

### Interactive mode

```bash
python -m src.main interactive       # type 'exit' or 'quit' to stop
```

### Options

Both `run` and `interactive` accept:

| Option | Alias | Description |
|--------|-------|-------------|
| `--cwd` | `-c` | Working directory the agent operates in (default: current dir) |
| `--model` | `-m` | OpenRouter model id, e.g. `anthropic/claude-3.5-sonnet` |
| `--system-prompt` | `-s` | Override the built-in system prompt |

```bash
# Run against another project, with a specific model
python -m src.main run --cwd /path/to/project --model openai/gpt-4 "Find all TODO comments"

# Custom system prompt
python -m src.main run -s "You are a Python expert" "Review my code"
```

## Tools

| Tool | Description |
|------|-------------|
| `read` | Read file contents; `offset`/`limit` for large files (truncates at 1000 lines / 100KB) |
| `write` | Create or overwrite a file, creating parent directories as needed |
| `edit` | Exact-match text replacement; supports multiple targeted edits per file |
| `bash` | Run a shell command in the working directory, with optional `timeout` |
| `grep` | Search file contents (regex or literal); prefers `rg`, falls back to pure Python |
| `find` | Find files by glob pattern; prefers `fd`, falls back to Python `glob` |
| `ls` | List directory contents, sorted, with `/` suffix for directories |

All tools resolve paths relative to the working directory, truncate large output (100KB / 1000
lines), and return structured results with graceful error handling.

## Architecture

```
src/
├── config.py           # Config + tool schemas (OpenAI function-calling format)
├── system_prompt.py    # System prompt builder
├── agent.py            # The agent loop
├── main.py             # Typer CLI (run / interactive)
├── llm/
│   └── openrouter.py   # Async OpenRouter client (httpx)
└── tools/
    ├── base.py         # Base tool + ToolResult
    ├── read.py  write.py  edit.py
    ├── bash.py  grep.py   find.py
    └── ls.py
```

## How it works

1. The user sends a prompt.
2. The agent sends the prompt + system prompt + tool schemas to OpenRouter.
3. The model replies with text and/or tool calls.
4. The agent executes each tool call and appends the results to the conversation.
5. Steps 2–4 repeat until the model stops calling tools (or `max_turns`, default 50, is reached).
6. The final response is printed.

## Differences from pi

| Feature | pi | Simple Agent Harness |
|---------|-----|----------------------|
| Language | TypeScript | Python |
| Interface | Full TUI | Minimal CLI |
| Streaming | Yes | No |
| Sessions / persistence | Yes | No |
| Skills / extensions | Yes | No |
| Auto-compaction | Yes | No |
| Providers | Multiple | OpenRouter only |
| Tool execution | Parallel | Sequential |

## License

MIT
