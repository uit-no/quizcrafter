FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

# Install Debian security updates the base image doesn't have yet
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/

# Install uv
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#installing-uv
COPY --from=ghcr.io/astral-sh/uv:0.8.24 /uv /uvx /bin/

# Place executables in the environment at the front of the path
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#using-the-environment
ENV PATH="/app/.venv/bin:$PATH"

# Compile bytecode
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#compiling-bytecode
ENV UV_COMPILE_BYTECODE=1

# uv Cache
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#caching
ENV UV_LINK_MODE=copy

# Dev dependencies (pytest, coverage, mypy, ruff, ...) are only installed when
# INSTALL_DEV=true, which docker-compose.override.yml sets for local development.
ARG INSTALL_DEV=false

# Install dependencies
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#intermediate-layers
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project $([ "$INSTALL_DEV" = "true" ] || echo --no-dev)

ENV PYTHONPATH=/app

COPY ./scripts /app/scripts

COPY ./pyproject.toml ./uv.lock ./alembic.ini /app/

COPY ./src /app/src
COPY ./alembic /app/alembic

# Sync the project
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#intermediate-layers
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen $([ "$INSTALL_DEV" = "true" ] || echo --no-dev)

# The base image's bundled pip is never used (uv manages the venv), and it
# carries known advisories (its own and its vendored setuptools code): remove it.
RUN pip uninstall --yes pip

# Create non-root user and transfer ownership (Azure security best practice)
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

# Run migrations then start FastAPI (WEB_CONCURRENCY configurable via Azure App Service app settings)
CMD ["bash", "/app/scripts/start.sh"]
