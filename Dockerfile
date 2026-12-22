# Written by `agents deploy`. Hardened version with security controls.
FROM ghcr.io/astral-sh/uv:0.11-debian-slim

# The agent checks the TLS certificates of Mistral's servers against the system CA certificates, which
# the base image does not ship.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# uv installs the Python version the project asks for, so the image needs none of its own.
ENV UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_INSTALL_DIR=/opt/python \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app
COPY . .
RUN uv sync --frozen --no-dev \
 && useradd --create-home --shell /usr/sbin/nologin agent \
 && chown -R agent:agent /app

# The worker does not need root.
USER agent

# Security: Resource limits and timeouts
ENV AGENTS_SDK_SANDBOX_RELEASE_AFTER_IDLE_SECONDS=3600 \
    AGENTS_SDK_IDLE_TIMEOUT_SECONDS=3600 \
    AGENTS_SDK_LIFETIME_LIMIT_SECONDS=14400 \
    LOG_LEVEL=INFO \
    DEBUG=false

CMD ["agents", "run-worker"]
