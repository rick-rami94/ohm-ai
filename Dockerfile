# Ohm AI — deterministic core (offline). MIT core, no AGPL components by default.
# Builds a minimal image that can run the offline demo and the standards build.
FROM python:3.14-slim

# Install uv (fast, lockfile-based dependency manager).
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Create a non-root user to run the app.
RUN useradd --create-home --uid 10001 ohm
WORKDIR /app

# Install dependencies first (better layer caching), then the project.
COPY pyproject.toml uv.lock README.md ./
COPY ohm_ai ./ohm_ai
RUN uv sync --frozen --no-dev \
    && chown -R ohm:ohm /app

USER ohm
ENV PATH="/app/.venv/bin:${PATH}"

# Default: run the offline, key-free demo. No network or LLM required.
CMD ["python", "-m", "ohm_ai.demo"]
