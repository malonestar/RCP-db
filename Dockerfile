FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Pull a recent uv release. Bump when uv has security/compat fixes worth picking up.
COPY --from=ghcr.io/astral-sh/uv:0.5.0 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY migrations ./migrations
COPY data ./data-defaults
COPY scripts ./scripts
RUN uv sync --frozen --no-dev

# sqlite3 cli is used by scripts/backup.sh
RUN apt-get update \
    && apt-get install -y --no-install-recommends sqlite3 cron \
    && rm -rf /var/lib/apt/lists/*

ENV PATH="/app/.venv/bin:${PATH}"
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)" || exit 1

# Entrypoint copies default config files on first boot then starts uvicorn.
COPY scripts/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh \
    && chmod +x /app/scripts/backup.sh \
    && echo "0 3 * * * /app/scripts/backup.sh >> /data/backups/cron.log 2>&1" > /etc/cron.d/rcpdb-backup \
    && chmod 0644 /etc/cron.d/rcpdb-backup
CMD ["/usr/local/bin/entrypoint.sh"]
