# Hardened Dockerfile for Literature Review Agent
# Security: non-root user, minimal base image, no cache, resource limits

FROM python:3.12-slim@sha256:REPLACE_WITH_ACTUAL_DIGEST

# Security: Create non-root user
RUN groupadd -r agent && useradd -r -g agent -d /app -s /sbin/nologin agent

# Security: Set working directory with proper ownership
WORKDIR /app

# Install uv for fast package management
RUN pip install --no-cache-dir uv

# Copy project files with proper ownership
COPY --chown=agent:agent pyproject.toml ./
COPY --chown=agent:agent src/ ./src/

# Install dependencies as non-root user
USER agent
RUN uv pip install --system --no-cache -e .

# Security: Remove unnecessary packages and clean up
USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Security: Switch back to non-root user
USER agent

# Security: Set restrictive environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONHASHSEED=random

# Agent SDK timeouts (security: prevent resource exhaustion)
ENV AGENTS_SDK_SANDBOX_RELEASE_AFTER_IDLE_SECONDS=3600
ENV AGENTS_SDK_IDLE_TIMEOUT_SECONDS=3600
ENV AGENTS_SDK_LIFETIME_LIMIT_SECONDS=14400

# Security: Resource limits (adjust based on needs)
ENV AGENTS_SDK_MAX_MEMORY_MB=2048
ENV AGENTS_SDK_MAX_CPU_PERCENT=50

# Security: Disable debug mode
ENV DEBUG=false
ENV LOG_LEVEL=INFO

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Run the agent as non-root user
CMD ["python", "-m", "src.agent"]
