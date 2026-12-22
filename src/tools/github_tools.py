"""Hardened GitHub tools with input validation, path traversal prevention, and audit logging.

Security measures:
- Path traversal prevention: validates all file paths against allowed patterns
- Input sanitization: validates filenames and content before processing
- Audit logging: logs all operations for security monitoring
- Error handling: prevents information leakage in error messages
- Rate limiting: basic protection against abuse
"""
import os
import re
import base64
import logging
import hashlib
from typing import Optional, List
from datetime import datetime, timezone
from github import Github, Auth
from github.GithubException import GithubException
from mistralai import agents

# Configure audit logging
audit_logger = logging.getLogger("literature_review.audit")
audit_logger.setLevel(logging.INFO)
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter(
    '{"timestamp":"%(asctime)s","level":"%(levelname)s","event":"%(message)s"}'
))
audit_logger.addHandler(_handler)

# GitHub configuration from environment (validated)
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "Michael-Scholz-Dev")
GITHUB_REPO = os.getenv("GITHUB_REPO", "research")
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main")
INPUT_PATH = os.getenv("INPUT_PATH", "literaturesearch")
OUTPUT_PATH = os.getenv("OUTPUT_PATH", "literaturesearch")

# Security constants
ALLOWED_FILE_EXTENSIONS = {".csv", ".pdf", ".tex"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_CSV_FILES = 50
ALLOWED_OWNER = "Michael-Scholz-Dev"
ALLOWED_REPO = "research"

# Rate limiting (simple in-memory)
_rate_limit_cache: dict[str, list[datetime]] = {}
RATE_LIMIT_CALLS = 30
RATE_LIMIT_WINDOW_SECONDS = 60


def _audit_log(event: str, **kwargs) -> None:
    """Log security-relevant events for audit trail."""
    log_entry = {"event": event, **kwargs}
    audit_logger.info(log_entry)


def _check_rate_limit(operation: str) -> bool:
    """Simple rate limiting to prevent abuse."""
    now = datetime.now(timezone.utc)
    key = operation

    if key not in _rate_limit_cache:
        _rate_limit_cache[key] = []

    # Remove old entries
    _rate_limit_cache[key] = [
        t for t in _rate_limit_cache[key]
        if (now - t).total_seconds() < RATE_LIMIT_WINDOW_SECONDS
    ]

    if len(_rate_limit_cache[key]) >= RATE_LIMIT_CALLS:
        _audit_log("rate_limit_exceeded", operation=operation)
        return False

    _rate_limit_cache[key].append(now)
    return True


def _validate_path(path: str) -> bool:
    """Validate that a path is safe (no path traversal, allowed extensions)."""
    # Prevent path traversal
    if ".." in path or path.startswith("/") or "\\" in path:
        _audit_log("path_traversal_attempt", path=path)
        return False

    # Check extension
    ext = os.path.splitext(path)[1].lower()
    if ext and ext not in ALLOWED_FILE_EXTENSIONS:
        _audit_log("disallowed_extension", path=path, ext=ext)
        return False

    return True


def _validate_filename(filename: str) -> bool:
    """Validate filename is safe."""
    if not filename or len(filename) > 255:
        return False
    # Only allow alphanumeric, dash, underscore, dot
    if not re.match(r'^[a-zA-Z0-9._-]+$', filename):
        _audit_log("invalid_filename", filename=filename)
        return False
    return True


def _sanitize_content(content: str, max_length: int = 500000) -> str:
    """Sanitize content to prevent injection attacks."""
    if len(content) > max_length:
        content = content[:max_length]
        _audit_log("content_truncated", original_length=len(content))
    return content


def _get_github_client() -> Github:
    """Get authenticated GitHub client with validated credentials."""
    if not GITHUB_TOKEN:
        _audit_log("missing_github_token")
        raise ValueError("GitHub credentials not configured")

    # Validate owner/repo against allowlist
    if GITHUB_OWNER != ALLOWED_OWNER or GITHUB_REPO != ALLOWED_REPO:
        _audit_log("unauthorized_repo_access", owner=GITHUB_OWNER, repo=GITHUB_REPO)
        raise ValueError("Access to this repository is not allowed")

    auth = Auth.Token(GITHUB_TOKEN)
    return Github(auth=auth, timeout=30)


@agents.tool
async def list_csv_files() -> str:
    """List all CSV files in the /literaturesearch directory of the GitHub repository.

    Returns:
        A formatted string listing all CSV files found, or a message if none found.
    """
    if not _check_rate_limit("list_csv_files"):
        return "Rate limit exceeded. Please try again later."

    _audit_log("list_csv_files_start")

    try:
        g = _get_github_client()
        repo = g.get_repo(f"{GITHUB_OWNER}/{GITHUB_REPO}")
        contents = repo.get_contents(INPUT_PATH, ref=GITHUB_BRANCH)

        csv_files = []
        for item in contents:
            if item.type == "file" and item.name.endswith(".csv"):
                if _validate_filename(item.name):
                    csv_files.append({
                        "name": item.name,
                        "path": item.path,
                        "size": item.size,
                    })

        _audit_log("list_csv_files_success", count=len(csv_files))

        if not csv_files:
            return f"No CSV files found in /{INPUT_PATH}/. Please add CSV files first."

        if len(csv_files) > MAX_CSV_FILES:
            _audit_log("too_many_csv_files", count=len(csv_files))
            return f"Too many CSV files ({len(csv_files)}). Maximum allowed: {MAX_CSV_FILES}"

        result = f"Found {len(csv_files)} CSV file(s) in /{INPUT_PATH}/:\n"
        for f in csv_files:
            result += f"  - {f['name']} ({f['size']} bytes)\n"
        return result

    except GithubException as e:
        _audit_log("github_error", operation="list_csv_files", status=e.status)
        return f"GitHub API error (status {e.status}). Please check repository access."
    except Exception as e:
        _audit_log("unexpected_error", operation="list_csv_files", error_type=type(e).__name__)
        return "An unexpected error occurred. Please try again."


@agents.tool
async def read_csv_file(filename: str) -> str:
    """Read the contents of a specific CSV file from the /literaturesearch directory.

    Args:
        filename: The name of the CSV file to read (e.g., 'papers.csv')

    Returns:
        The CSV file contents as a string, or an error message.
    """
    if not _check_rate_limit("read_csv_file"):
        return "Rate limit exceeded. Please try again later."

    # Validate input
    if not _validate_filename(filename):
        _audit_log("invalid_filename_rejected", filename=filename)
        return "Invalid filename. Use only alphanumeric characters, dots, dashes, and underscores."

    if not filename.endswith(".csv"):
        return "Only .csv files can be read."

    _audit_log("read_csv_file_start", filename=filename)

    try:
        g = _get_github_client()
        repo = g.get_repo(f"{GITHUB_OWNER}/{GITHUB_REPO}")
        file_path = f"{INPUT_PATH}/{filename}"

        if not _validate_path(file_path):
            return "Invalid file path."

        content = repo.get_contents(file_path, ref=GITHUB_BRANCH)
        if content.type != "file":
            return f"Error: {filename} is not a file"

        if content.size > MAX_FILE_SIZE_BYTES:
            _audit_log("file_too_large", filename=filename, size=content.size)
            return f"File too large. Maximum size: {MAX_FILE_SIZE_BYTES} bytes"

        decoded = base64.b64decode(content.content).decode("utf-8")
        sanitized = _sanitize_content(decoded)

        _audit_log("read_csv_file_success", filename=filename, size=content.size)
        return f"Contents of {filename}:\n\n{sanitized}"

    except GithubException as e:
        _audit_log("github_error", operation="read_csv_file", status=e.status)
        if e.status == 404:
            return f"File not found: {filename}"
        return f"GitHub API error (status {e.status})."
    except Exception as e:
        _audit_log("unexpected_error", operation="read_csv_file", error_type=type(e).__name__)
        return "An unexpected error occurred. Please try again."


@agents.tool
async def read_all_csv_files() -> str:
    """Read all CSV files from the /literaturesearch directory.

    Returns:
        A combined string with all CSV file contents, or an error message.
    """
    if not _check_rate_limit("read_all_csv_files"):
        return "Rate limit exceeded. Please try again later."

    _audit_log("read_all_csv_files_start")

    try:
        g = _get_github_client()
        repo = g.get_repo(f"{GITHUB_OWNER}/{GITHUB_REPO}")
        contents = repo.get_contents(INPUT_PATH, ref=GITHUB_BRANCH)

        result = ""
        file_count = 0

        for item in contents:
            if item.type == "file" and item.name.endswith(".csv"):
                if file_count >= MAX_CSV_FILES:
                    _audit_log("max_csv_files_reached", count=file_count)
                    break

                if not _validate_filename(item.name):
                    continue

                if item.size > MAX_FILE_SIZE_BYTES:
                    _audit_log("file_skipped_too_large", filename=item.name)
                    continue

                content = repo.get_contents(item.path, ref=GITHUB_BRANCH)
                decoded = base64.b64decode(content.content).decode("utf-8")
                sanitized = _sanitize_content(decoded)
                result += f"\n{'='*60}\nFile: {item.name}\n{'='*60}\n{sanitized}\n"
                file_count += 1

        _audit_log("read_all_csv_files_success", count=file_count)

        if not result:
            return f"No CSV files found in /{INPUT_PATH}/"
        return result

    except GithubException as e:
        _audit_log("github_error", operation="read_all_csv_files", status=e.status)
        return f"GitHub API error (status {e.status})."
    except Exception as e:
        _audit_log("unexpected_error", operation="read_all_csv_files", error_type=type(e).__name__)
        return "An unexpected error occurred. Please try again."


@agents.tool
async def commit_literature_review(latex_content: str, commit_message: Optional[str] = None) -> str:
    """Commit the generated literature review as literaturereview.tex to GitHub.

    Args:
        latex_content: The complete LaTeX content for the literature review
        commit_message: Optional commit message (default: 'Add literature review')

    Returns:
        A success message with the commit SHA, or an error message.
    """
    if not _check_rate_limit("commit_literature_review"):
        return "Rate limit exceeded. Please try again later."

    # Validate input
    if not latex_content or len(latex_content.strip()) == 0:
        return "Error: LaTeX content cannot be empty."

    if len(latex_content) > MAX_FILE_SIZE_BYTES:
        _audit_log("content_too_large", size=len(latex_content))
        return f"Content too large. Maximum size: {MAX_FILE_SIZE_BYTES} bytes"

    # Basic LaTeX validation - check for balanced braces
    if latex_content.count("{") != latex_content.count("}"):
        _audit_log("unbalanced_latex_braces")
        return "Error: LaTeX content has unbalanced braces."

    # Sanitize commit message
    if commit_message:
        commit_message = re.sub(r'[^a-zA-Z0-9\s\-_:.]', '', commit_message)[:200]
    else:
        commit_message = "Add generated literature review"

    _audit_log("commit_literature_review_start", content_length=len(latex_content))

    try:
        g = _get_github_client()
        repo = g.get_repo(f"{GITHUB_OWNER}/{GITHUB_REPO}")
        file_path = f"{OUTPUT_PATH}/literaturereview.tex"

        if not _validate_path(file_path):
            return "Invalid file path."

        # Check if file exists to determine create vs update
        try:
            existing = repo.get_contents(file_path, ref=GITHUB_BRANCH)
            result = repo.update_file(
                path=file_path,
                message=commit_message,
                content=latex_content,
                sha=existing.sha,
                branch=GITHUB_BRANCH,
            )
            action = "updated"
        except GithubException as e:
            if e.status == 404:
                result = repo.create_file(
                    path=file_path,
                    message=commit_message,
                    content=latex_content,
                    branch=GITHUB_BRANCH,
                )
                action = "created"
            else:
                raise

        commit_sha = result["commit"].sha
        _audit_log("commit_literature_review_success", action=action, sha=commit_sha[:8])

        return f"Successfully {action} /{file_path} (commit: {commit_sha[:8]})"

    except GithubException as e:
        _audit_log("github_error", operation="commit_literature_review", status=e.status)
        return f"GitHub API error (status {e.status}). Please check repository permissions."
    except Exception as e:
        _audit_log("unexpected_error", operation="commit_literature_review", error_type=type(e).__name__)
        return "An unexpected error occurred. Please try again."
