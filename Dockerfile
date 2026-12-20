# Image for the barber shop agent: Python, the code and the dummy data.
# Ollama is not inside this image. Run Ollama on your Mac (or in its own
# container) and point the app at it with the OLLAMA_HOST variable.

# The official uv image, only used while building (uv itself isn't in the final image).
FROM ghcr.io/astral-sh/uv:0.13.15 AS uv

FROM python:3.12-slim

# Don't write .pyc files, and show output straight away.
# uv must use this image's Python instead of downloading its own.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy

# Install Debian's security fixes. The python image on Docker Hub can be a few
# days behind them, and the Trivy scan in CI fails on fixed HIGH or CRITICAL issues.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the exact versions from uv.lock, without the dev tools (pytest, pre-commit).
# This comes before copying the code, so Docker reuses the layer when only the code changes.
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=from=uv,source=/uv,target=/bin/uv \
    uv sync --locked --no-dev --no-cache

COPY reviews.py vector.py mcp_server.py mcp_client.py main.py ./
COPY data/ data/

# Run as a normal user, not root. The user owns /app so it can create chroma_db/,
# but can't change the code files. A numeric id lets Kubernetes check runAsNonRoot.
RUN useradd --create-home --uid 10001 appuser && chown 10001 /app
USER 10001

# Use the virtual environment that uv created.
ENV PATH="/app/.venv/bin:$PATH"

CMD ["python", "main.py"]
