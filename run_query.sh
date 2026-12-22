#!/bin/bash
# Non-interactive runner for the Literature Review Agent
# Usage: ./run_query.sh "research questions" [max_words]

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if [ -z "$1" ]; then
    echo "Usage: $0 \"research questions\" [max_words]"
    echo "Example: $0 \"What are the key themes in AI healthcare?\" 3000"
    exit 1
fi

RESEARCH_QUESTIONS="$1"
MAX_WORDS="${2:-3000}"

# Load environment variables
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | grep -v '^$' | xargs)
fi

if [ -z "$MISTRAL_API_KEY" ]; then
    echo "Error: MISTRAL_API_KEY is not set. Check .env file."
    exit 1
fi

if [ -z "$GITHUB_TOKEN" ]; then
    echo "Error: GITHUB_TOKEN is not set. Check .env file."
    exit 1
fi

echo "=== Literature Review Agent ==="
echo "Research Questions: $RESEARCH_QUESTIONS"
echo "Max Words: $MAX_WORDS"
echo ""

python3 -c "
import asyncio
import sys
sys.path.insert(0, '.')
from src.agent import agent
from mistralai import agents

async def run():
    msg = f'''Please generate a literature review:

Research Questions: {RESEARCH_QUESTIONS}
Maximum Word Count: {MAX_WORDS}

Steps:
1. Read requirements from LiteratureReview.pdf using read_requirements_pdf
2. Read all CSV files using read_all_csv_files
3. Generate a structured LaTeX literature review
4. Commit using commit_literature_review'''
    
    state = await agent.run(msg)
    if isinstance(state, agents.Completed):
        print(state.text)
    else:
        print(f'Agent did not complete: {state}')

asyncio.run(run())
"
