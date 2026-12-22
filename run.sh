#!/bin/bash
# Local runner for the Literature Review Agent
# Usage: ./run.sh

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "=== Literature Review Agent - Local Runner ==="
echo ""

# Check for .env file
if [ ! -f ".env" ]; then
    echo "Warning: .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "Please edit .env and add your MISTRAL_API_KEY and GITHUB_TOKEN"
    echo "Then run this script again."
    exit 1
fi

# Load environment variables
export $(grep -v '^#' .env | grep -v '^$' | xargs)

# Check required variables
if [ -z "$MISTRAL_API_KEY" ]; then
    echo "Error: MISTRAL_API_KEY is not set in .env"
    exit 1
fi

if [ -z "$GITHUB_TOKEN" ]; then
    echo "Error: GITHUB_TOKEN is not set in .env"
    exit 1
fi

# Check if dependencies are installed
if ! python3 -c "from mistralai import agents" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install "mistralai-agents[cloud]>=1.2.1,<1.3" pypdf pandas pygithub python-dotenv aiohttp
fi

echo "Starting agent..."
echo ""

# Run the agent
python3 -m src.agent
