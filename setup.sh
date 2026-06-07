#!/bin/bash
# Setup script for Simple Agent Harness

set -e

echo "Setting up Simple Agent Harness..."

# Check if Python 3.10+ is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -e .

# Check for .env file
if [ ! -f ".env" ]; then
    echo ""
    echo "WARNING: .env file not found!"
    echo "Please copy .env.example to .env and add your OpenRouter API key:"
    echo "  cp .env.example .env"
    echo "  # Edit .env and add your OPENROUTER_API_KEY"
else
    echo ""
    echo ".env file found"
fi

echo ""
echo "Setup complete!"
echo ""
echo "To use the agent:"
echo "  source venv/bin/activate"
echo "  python -m src.main run \"Your prompt here\""
echo "  python -m src.main interactive"
echo ""