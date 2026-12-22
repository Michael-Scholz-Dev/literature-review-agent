"""Helper script to call the deployed Mistral Cloud literature review agent."""
import os
import sys
import json
import asyncio
import aiohttp

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
AGENT_ID = os.getenv("LITERATURE_REVIEW_AGENT_ID", "literature-review-agent")
API_BASE = "https://api.mistral.ai/v1"


async def call_agent(research_questions: str, max_words: int = 3000) -> dict:
    """Call the deployed Mistral agent with research questions and word count.

    Args:
        research_questions: The research questions to address
        max_words: Maximum word count for the review

    Returns:
        The agent's response as a dictionary
    """
    if not MISTRAL_API_KEY:
        return {"error": "MISTRAL_API_KEY environment variable is not set"}

    url = f"{API_BASE}/agents/completions"
    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type": "application/json",
    }

    message = f"""Please generate a literature review with the following parameters:

Research Questions: {research_questions}
Maximum Word Count: {max_words}

Steps:
1. Read the requirements from LiteratureReview.pdf using read_requirements_pdf
2. Read all CSV files using read_all_csv_files
3. Generate a structured LaTeX literature review
4. Commit it using commit_literature_review"""

    payload = {
        "agent_id": AGENT_ID,
        "messages": [{"role": "user", "content": message}],
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    return {"error": f"API returned {response.status}: {error_text}"}
    except Exception as e:
        return {"error": f"Request failed: {str(e)}"}


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python call_agent.py "research questions" [--words N]")
        sys.exit(1)

    research_questions = sys.argv[1]
    max_words = 3000

    if "--words" in sys.argv:
        idx = sys.argv.index("--words")
        if idx + 1 < len(sys.argv):
            max_words = int(sys.argv[idx + 1])

    print(f"Calling agent with:")
    print(f"  Research questions: {research_questions}")
    print(f"  Max words: {max_words}")
    print()

    result = asyncio.run(call_agent(research_questions, max_words))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
