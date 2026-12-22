# Hardened Dockerfile for Literature Review Agent
FROM python:3.12-slim

RUN groupadd -r agent && useradd -r -g agent -d /app -s /sbin/nologin agent

WORKDIR /app

# Install dependencies directly
RUN pip install --no-cache-dir \
    "mistralai-agents[cloud]>=1.2.1,<1.3" \
    pypdf \
    pandas \
    pygithub \
    python-dotenv \
    aiohttp

COPY --chown=agent:agent src/ ./src/
COPY --chown=agent:agent main.py ./

USER agent

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV LOG_LEVEL=INFO
ENV DEBUG=false

ENV AGENTS_SDK_SANDBOX_RELEASE_AFTER_IDLE_SECONDS=3600
ENV AGENTS_SDK_IDLE_TIMEOUT_SECONDS=3600
ENV AGENTS_SDK_LIFETIME_LIMIT_SECONDS=14400

CMD ["python", "-m", "src.agent"]
