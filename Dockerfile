FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS builder
WORKDIR /app
ENV UV_PYTHON_PREFERENCE=only-system UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock README.md ./
COPY cartei_db/ cartei_db/
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.15-slim-bookworm
RUN groupadd --system --gid 10001 cartei \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin cartei
WORKDIR /app
COPY --from=builder --chown=10001:10001 /app/.venv /app/.venv
COPY --chown=10001:10001 alembic.ini ./
COPY --chown=10001:10001 migrations/ migrations/
ENV PATH="/app/.venv/bin:$PATH"
USER cartei
RUN python -c "import alembic, cartei_db, cartei_db.models"
CMD ["alembic", "upgrade", "head"]
