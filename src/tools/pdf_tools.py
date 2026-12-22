"""Hardened PDF tools with input validation and security logging."""
import os
import base64
import io
import logging
from github import Github, Auth
from github.GithubException import GithubException
from pypdf import PdfReader
from mistralai import agents

from src.tools.github_tools import (
    _get_github_client,
    _audit_log,
    _check_rate_limit,
    _validate_path,
    GITHUB_OWNER,
    GITHUB_REPO,
    GITHUB_BRANCH,
    INPUT_PATH,
    MAX_FILE_SIZE_BYTES,
)

PDF_FILENAME = os.getenv("PDF_FILENAME", "LiteratureReview.pdf")
MAX_PDF_PAGES = 100
MAX_PDF_TEXT_LENGTH = 50000


@agents.tool
async def read_requirements_pdf() -> str:
    """Read and extract text from the LiteratureReview.pdf file.

    This PDF contains the requirements and guidelines for a high-quality
    scientific literature review that the agent should follow.

    Returns:
        The extracted text content from the PDF, or an error message.
    """
    if not _check_rate_limit("read_requirements_pdf"):
        return "Rate limit exceeded. Please try again later."

    _audit_log("read_requirements_pdf_start")

    try:
        g = _get_github_client()
        repo = g.get_repo(f"{GITHUB_OWNER}/{GITHUB_REPO}")
        file_path = f"{INPUT_PATH}/{PDF_FILENAME}"

        if not _validate_path(file_path):
            return "Invalid file path."

        content = repo.get_contents(file_path, ref=GITHUB_BRANCH)
        if content.type != "file":
            return f"Error: {PDF_FILENAME} is not a file"

        if content.size > MAX_FILE_SIZE_BYTES:
            _audit_log("pdf_too_large", size=content.size)
            return f"PDF too large. Maximum size: {MAX_FILE_SIZE_BYTES} bytes"

        pdf_bytes = base64.b64decode(content.content)

        pdf_reader = PdfReader(io.BytesIO(pdf_bytes))

        if len(pdf_reader.pages) > MAX_PDF_PAGES:
            _audit_log("pdf_too_many_pages", pages=len(pdf_reader.pages))
            return f"PDF has too many pages ({len(pdf_reader.pages)}). Maximum: {MAX_PDF_PAGES}"

        text = ""
        for i, page in enumerate(pdf_reader.pages):
            if i >= MAX_PDF_PAGES:
                break
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

            if len(text) > MAX_PDF_TEXT_LENGTH:
                text = text[:MAX_PDF_TEXT_LENGTH]
                _audit_log("pdf_text_truncated", original_length=len(text))
                break

        _audit_log("read_requirements_pdf_success", text_length=len(text))
        return f"Requirements from {PDF_FILENAME}:\n\n{text}"

    except GithubException as e:
        _audit_log("github_error", operation="read_requirements_pdf", status=e.status)
        if e.status == 404:
            return f"PDF not found: {PDF_FILENAME}"
        return f"GitHub API error (status {e.status})."
    except Exception as e:
        _audit_log("unexpected_error", operation="read_requirements_pdf", error_type=type(e).__name__)
        return "An unexpected error occurred while reading the PDF. Please try again."
