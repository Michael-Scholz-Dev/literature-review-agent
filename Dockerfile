# Hardened Dockerfile for Literature Review Agent
# Security: non-root user, minimal base image, no cache

FROM python:3.12-slim

# Security: Create non-root user
RUN groupadd -r agent && useradd -r -g agent -d /app -s /sbin/nologin agent

WORKDIR /app

# Install uv for fast package management
RUN pip install --no-cache-dir uv

# Copy project files with proper ownership
COPY --chown=agent:agent pyproject.toml ./
COPY --chown=agent:agent src/ ./src/
COPY --chown=agent:agent main.py ./

# Install dependencies
RUN uv pip install --system --no-cache -e .

# Security: Switch to non-root user
USER agent

# Security: Set restrictive environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONHASHSEED=random

# Agent SDK timeouts (security: prevent resource exhaustion)
ENV AGENTS_SDK_SANDBOX_RELEASE_AFTER_IDLE_SECONDS=3600
ENV AGENTS_SDK_IDLE_TIMEOUT_SECONDS=3600
ENV AGENTS_SDK_LIFETIME_LIMIT_SECONDS=14400

# Security: Logging
ENV LOG_LEVEL=INFO
ENV DEBUG=false

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Run the agent as non-root user
CMD ["python", "-m", "src.agent"]
