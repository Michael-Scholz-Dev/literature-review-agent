# Literature Review Agent - Complete Setup Guide

This guide walks you through setting up and using the Literature Review Agent,
which can be used both as a **Mistral Cloud-deployed agent** (via Mistral Agent SDK)
and as a **Vibe-native custom agent**.

## Table of Contents

1. [Project Overview](#project-overview)
2. [Prerequisites](#prerequisites)
3. [Option A: Vibe-Native Agent (Recommended for Quick Start)](#option-a-vibe-native-agent-recommended-for-quick-start)
4. [Option B: Mistral Cloud Deployment](#option-b-mistral-cloud-deployment)
5. [Adding CSV Data](#adding-csv-data)
6. [Usage](#usage)
7. [Troubleshooting](#troubleshooting)

---

## Project Overview

The Literature Review Agent:
- Reads CSV files from `/literaturesearch` on `Michael-Scholz-Dev/research`
- Reads `LiteratureReview.pdf` for quality requirements
- Generates structured LaTeX literature reviews
- Commits results as `literaturereview.tex` to GitHub

## Prerequisites

- **Mistral API Key**: Get one from [console.mistral.ai](https://console.mistral.ai)
- **GitHub Personal Access Token**: With `repo` scope
- **Vibe** installed and configured
- **Python 3.12+** (for Mistral SDK option)

## Option A: Vibe-Native Agent (Recommended for Quick Start)

This approach uses Vibe's built-in tools directly - no cloud deployment needed.

### Step 1: Install the Custom Agent

```bash
# Copy the agent profile to your Vibe agents directory
mkdir -p ~/.vibe/agents
cp vibe-agent/literature-review.toml ~/.vibe/agents/
```

### Step 2: Install the Skill (Optional)

```bash
# Copy the skill to your Vibe skills directory
mkdir -p ~/.vibe/skills/literature-review
cp vibe-skill/SKILL.md ~/.vibe/skills/literature-review/
```

### Step 3: Start Using It

In Vibe, you can either:
- Select the agent: Use `/agent` and choose "Literature Review"
- Or use the skill: `/literature-review "your research questions" --words 3000`

---

## Option B: Mistral Cloud Deployment

This approach deploys the agent to Mistral Cloud using the Mistral Agent SDK.

### Step 1: Set Up Environment

```bash
cd literature-review-agent
cp .env.example .env
# Edit .env with your MISTRAL_API_KEY and GITHUB_TOKEN
```

### Step 2: Install Dependencies

```bash
uv add "mistralai-agents[cloud]>=1.2.1,<1.3"
# Or with pip:
pip install "mistralai-agents[cloud]>=1.2.1,<1.3" pypdf pandas pygithub python-dotenv
```

### Step 3: Test Locally

```bash
python -m src.agent
```

### Step 4: Deploy to Mistral Cloud

```bash
# Make the deploy script executable
chmod +x deploy.sh

# Run deployment (requires MISTRAL_API_KEY and GITHUB_TOKEN)
./deploy.sh
```

Or manually:
```bash
# Initialize git and push to GitHub
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/Michael-Scholz-Dev/literature-review-agent.git
git push -u origin main

# Deploy with Mistral CLI
mistral agents deploy --name literature-review-agent
```

### Step 5: Interact via Vibe

After deployment, set the agent ID:
```bash
export LITERATURE_REVIEW_AGENT_ID="literature-review-agent"
```

Then use the Vibe skill which will call the deployed agent.

---

## Adding CSV Data

1. Create CSV files with your literature data (see `samples/papers_template.csv`)
2. Upload them to `/literaturesearch` on `Michael-Scholz-Dev/research`
3. The agent will automatically read all `.csv` files in that directory

### CSV Format

Required columns:
- `title`: Paper title
- `authors`: Author names
- `year`: Publication year
- `journal`: Journal/conference name
- `abstract`: Paper abstract

Optional columns:
- `doi`, `keywords`, `methodology`, `findings`, `limitations`, `url`, `citation_count`

---

## Usage

### Via Vibe Skill

```
/literature-review "What are the key themes in machine learning for healthcare?" --words 2500
```

### Via Vibe Custom Agent

1. Select the "Literature Review" agent
2. Send a message like:
   
   > Generate a literature review on "climate change impacts on biodiversity" with a maximum of 3000 words.

### Via Mistral Cloud API

```bash
curl https://api.mistral.ai/v1/agents/completions \
  -X POST \
  -H "Authorization: Bearer $MISTRAL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "literature-review-agent",
    "messages": [{
      "role": "user",
      "content": "Generate a literature review on topic X with max 3000 words"
    }]
  }'
```

---

## Project Structure

```
literature-review-agent/
├── src/
│   ├── agent.py              # Main Mistral Agent SDK agent
│   └── tools/
│       ├── github_tools.py   # GitHub read/commit tools
│       └── pdf_tools.py      # PDF reading tools
├── vibe-skill/
│   ├── SKILL.md              # Vibe skill definition
│   └── call_agent.py         # Helper to call deployed agent
├── vibe-agent/
│   └── literature-review.toml # Vibe custom agent profile
├── samples/
│   └── papers_template.csv   # CSV format template
├── Dockerfile                # Cloud deployment config
├── pyproject.toml            # Python dependencies
├── deploy.sh                 # Deployment script
├── .env.example              # Environment template
└── README.md                 # Project README
```

---

## Troubleshooting

### "No CSV files found"
- Ensure CSV files are uploaded to `/literaturesearch` on GitHub
- Check that files have `.csv` extension
- Verify `GITHUB_TOKEN` has read access to the repository

### "Error reading PDF"
- Ensure `LiteratureReview.pdf` exists in `/literaturesearch`
- Check that the PDF is not corrupted
- Verify `GITHUB_TOKEN` has read access

### "Error committing file"
- Ensure `GITHUB_TOKEN` has write access (`repo` scope)
- Check that the branch exists (default: `main`)
- Verify the output path is correct

### Mistral Cloud Deployment Issues
- Ensure the GitHub repository is accessible
- Check that the Dockerfile builds correctly
- Verify `MISTRAL_API_KEY` is set in the deployment environment
- Check Mistral Studio for deployment logs

---

## Next Steps

1. **Add your CSV data** to `/literaturesearch` on GitHub
2. **Choose your interaction mode** (Vibe-native or Mistral Cloud)
3. **Generate your first review** with `/literature-review` or the custom agent
4. **Iterate** on the research questions and word count as needed
