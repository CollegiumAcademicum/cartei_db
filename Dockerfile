FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS builder
WORKDIR /app
ENV UV_PYTHON_PREFERENCE=only-system UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock ./
COPY cartei_db/ cartei_db/
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.14-slim-bookworm
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin cartei
WORKDIR /app
COPY --from=builder --chown=cartei:cartei /app/.venv /app/.venv
COPY --chown=cartei:cartei alembic.ini ./
COPY --chown=cartei:cartei migrations/ migrations/
ENV PATH="/app/.venv/bin:$PATH"
USER cartei
CMD ["alembic", "upgrade", "head"]
