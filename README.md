# Literature Review Agent

A Mistral Agent SDK project that generates structured literature reviews from CSV data stored in a GitHub repository.

## Features

- Reads CSV files from `/literaturesearch` on GitHub
- Reads `LiteratureReview.pdf` for quality requirements
- Generates structured literature reviews in LaTeX format
- Commits results as `literaturereview.tex` to GitHub
- Accepts research questions and word count as input

## Project Structure

```
literature-review-agent/
├── src/
│   ├── agent.py              # Main agent definition
│   └── tools/
│       ├── github_tools.py   # GitHub read/commit tools
│       └── pdf_tools.py      # PDF reading tools
├── Dockerfile                # Cloud deployment configuration
├── pyproject.toml            # Project dependencies
├── .env.example              # Environment variables template
└── README.md                 # This file
```

## Setup

1. **Install dependencies:**
   ```bash
   uv add "mistralai-agents[cloud]>=1.2.1,<1.3"
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your MISTRAL_API_KEY and GITHUB_TOKEN
   ```

3. **Run locally:**
   ```bash
   python -m src.agent
   ```

## Deployment to Mistral Cloud

1. **Push to GitHub:**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy:**
   ```bash
   mistral agents deploy
   ```

## Usage

Once deployed, the agent can be invoked with:
- Research questions (text)
- Maximum word count (number)

The agent will:
1. Read quality requirements from the PDF
2. Read all CSV files from the repository
3. Generate a structured LaTeX literature review
4. Commit it to `/literaturesearch/literaturereview.tex`

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MISTRAL_API_KEY` | Mistral API key | Required |
| `GITHUB_TOKEN` | GitHub personal access token | Required |
| `GITHUB_OWNER` | Repository owner | `Michael-Scholz-Dev` |
| `GITHUB_REPO` | Repository name | `research` |
| `GITHUB_BRANCH` | Branch to use | `main` |
| `INPUT_PATH` | Path to read CSVs from | `literaturesearch` |
| `OUTPUT_PATH` | Path to commit output to | `literaturesearch` |
| `PDF_FILENAME` | Name of the requirements PDF | `LiteratureReview.pdf` |
