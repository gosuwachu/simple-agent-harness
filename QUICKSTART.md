# Quick Start Guide

## 1. Setup (One Time)

```bash
cd /home/piotr/src/simple-agent-harness

# Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -e .

# Configure API key
cp .env.example .env
# Edit .env and add your OpenRouter API key:
# OPENROUTER_API_KEY=sk-or-v1-...
```

## 2. Run the Agent

### Single Prompt
```bash
source venv/bin/activate
python -m src.main run "List all Python files in the current directory"
```

### Interactive Mode
```bash
source venv/bin/activate
python -m src.main interactive
```

### With Options
```bash
# Specify working directory
python -m src.main run --cwd /path/to/project "Find all TODO comments"

# Use a different model
python -m src.main run --model openai/gpt-4 "Explain this codebase"

# Custom system prompt
python -m src.main run --system-prompt "You are a Python expert" "Review my code"
```

## 3. Test It

```bash
# Quick test
python test_agent.py

# Interactive demo
python demo.py
```

## 4. Example Session

```
$ python -m src.main run "Create a hello.py file that prints 'Hello, World!'"

[Tool Call]: write({
  "path": "hello.py",
  "content": "print('Hello, World!')"
})
[Tool Result]: Successfully wrote 24 bytes to hello.py

[Assistant]: I've created hello.py with a simple print statement.

============================================================
Final Response:
============================================================
I've created hello.py with a simple print statement.
```

## 5. Available Tools

- **read**: Read file contents
- **write**: Create or overwrite files
- **edit**: Make precise edits with exact text replacement
- **bash**: Execute shell commands
- **grep**: Search file contents for patterns
- **find**: Find files by glob pattern
- **ls**: List directory contents

## 6. Troubleshooting

### "OPENROUTER_API_KEY not set"
- Make sure you created `.env` from `.env.example`
- Add your API key to `.env`

### "ModuleNotFoundError: No module named 'src'"
- Make sure you're in the project directory
- Activate the virtual environment: `source venv/bin/activate`

### Tool errors
- Some tools (grep, find) work better with `rg` and `fd` installed
- They fall back to Python implementations if not available

## 7. Next Steps

- Read `README.md` for full documentation
- Read `IMPLEMENTATION.md` for technical details
- Modify `src/config.py` to change defaults
- Add custom tools in `src/tools/`