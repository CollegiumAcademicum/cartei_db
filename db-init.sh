#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=.env
[ -f .env ] && set -a && source .env && set +a

export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://cartei:cartei@localhost:5432/cartei}"
export POSTGRES_DSN="${POSTGRES_DSN:-postgresql://cartei:cartei@localhost:5432/cartei}"
: "${AG_ABFRAGE_PASSWORD:?AG_ABFRAGE_PASSWORD not set in .env}"
export AG_ABFRAGE_PASSWORD

# Podman like the deployment; COMPOSE="docker compose" if you only have Docker.
read -r -a compose <<< "${COMPOSE:-podman compose}"
"${compose[@]}" up -d
until "${compose[@]}" exec -T db pg_isready -U cartei >/dev/null 2>&1; do sleep 1; done
uv run alembic upgrade head

# Read DSN and password from environment via psql \getenv (PG 15+) so neither
# secret appears on the process command line (/proc/<pid>/cmdline).
psql -v ON_ERROR_STOP=1 <<'SQL'
\getenv dsn POSTGRES_DSN
\connect :dsn
\include db-grants.sql
\getenv pw AG_ABFRAGE_PASSWORD
SELECT format('ALTER ROLE ag_abfrage_svc WITH PASSWORD %L', :'pw') \gexec
SQL
