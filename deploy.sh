#!/bin/bash
# Deployment script for the Literature Review Agent
# Usage: ./deploy.sh

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_OWNER="Michael-Scholz-Dev"
REPO_NAME="research"
AGENT_REPO_NAME="literature-review-agent"

echo "=== Literature Review Agent Deployment ==="
echo ""

# Check for required environment variables
if [ -z "$MISTRAL_API_KEY" ]; then
    echo "Error: MISTRAL_API_KEY is not set"
    echo "Please set it with: export MISTRAL_API_KEY=your_key_here"
    exit 1
fi

if [ -z "$GITHUB_TOKEN" ]; then
    echo "Error: GITHUB_TOKEN is not set"
    echo "Please set it with: export GITHUB_TOKEN=your_token_here"
    exit 1
fi

echo "Step 1: Initializing git repository..."
cd "$PROJECT_DIR"

if [ ! -d ".git" ]; then
    git init
    git add .
    git commit -m "Initial commit: Literature Review Agent"
    echo "Git repository initialized."
else
    echo "Git repository already exists."
fi

echo ""
echo "Step 2: Creating GitHub repository (if needed)..."

# Check if repo exists on GitHub
if curl -s -H "Authorization: token $GITHUB_TOKEN" \
    "https://api.github.com/repos/$REPO_OWNER/$AGENT_REPO_NAME" | grep -q '"full_name"'; then
    echo "Repository $REPO_OWNER/$AGENT_REPO_NAME already exists."
else
    echo "Creating repository $REPO_OWNER/$AGENT_REPO_NAME..."
    curl -s -X POST \
        -H "Authorization: token $GITHUB_TOKEN" \
        -H "Accept: application/vnd.github.v3+json" \
        "https://api.github.com/user/repos" \
        -d "{\"name\":\"$AGENT_REPO_NAME\",\"private\":false,\"description\":\"Mistral Agent for generating literature reviews\"}"
    echo "Repository created."
fi

echo ""
echo "Step 3: Pushing to GitHub..."

git remote remove origin 2>/dev/null || true
git remote add origin "https://$GITHUB_TOKEN@github.com/$REPO_OWNER/$AGENT_REPO_NAME.git"
git branch -M main
git push -u origin main --force

echo "Pushed to GitHub."

echo ""
echo "Step 4: Deploying to Mistral Cloud..."

# Check if mistral CLI is installed
if ! command -v mistral &> /dev/null; then
    echo "Installing Mistral CLI..."
    pip install mistralai
fi

# Deploy the agent
mistral agents deploy --name "literature-review-agent"

echo ""
echo "=== Deployment Complete ==="
echo ""
echo "Your agent is now deployed on Mistral Cloud."
echo "Agent name: literature-review-agent"
echo ""
echo "To interact with it via Vibe, use:"
echo "  /literature-review \"Your research questions\" --words 3000"
