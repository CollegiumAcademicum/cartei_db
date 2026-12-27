# cartei_db

**Schema source of truth** for CArtei, the tenant management system of Collegium
Academicum: SQLAlchemy 2.0 models + Alembic migrations, imported by the CArtei web
app (as `managed=False` mirrors) and by `cartei_vision`. Part of the
[`cartei_project`](https://github.com/CollegiumAcademicum/cartei_project) umbrella repo.

Before changing the schema, read the [conventions](https://github.com/CollegiumAcademicum/cartei_project/blob/main/docs/conventions.md):
§1 (schema rule and **merge order**: add here first, drop only after CArtei stopped
using it), §3 (models, migrations on a non-empty production DB) and §6 (`Historized`
audit trail, append-only tables).

`main` is migrated in prod at 04:00, `test` on
[staging](https://cartei-staging.ca-hd.de) a few minutes after a push. Try a migration there
before opening the PR to `main`; never merge `test` into `main` (conventions §12).

## Layout

| Path | What |
|------|------|
| `cartei_db/models/` | One model per file, re-exported in `__init__.py` |
| `cartei_db/base.py` | `Base`, `Historized` (audit trigger → `entity_history`), actor contextvars |
| `cartei_db/enums.py` | Enums |
| `cartei_db/document_triggers.py` | Append-only triggers for document tables |
| `migrations/versions/` | Alembic migrations (`<rev>_<slug>.py`) |
| `db-grants.sql` | Scoped DB roles per service |

## Setup

```bash
cp .env.example .env
# fill in passwords in .env
./db-init.sh
```

This starts a local Postgres 16 container, runs the Alembic migrations and applies
the role grants. New migration: change the model, then
`uv run alembic revision --autogenerate -m "<slug>"` and review the result.

## Running tests

```bash
DATABASE_URL=postgresql+psycopg://cartei:cartei@localhost:5432/cartei uv run pytest
```

## Using in a microservice

```toml
# pyproject.toml
dependencies = [
    "cartei-db @ git+https://github.com/CollegiumAcademicum/cartei_db.git",
]
```

```python
from cartei_db.models import Tenant
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

engine = create_engine(os.environ["DATABASE_URL"])
with Session(engine) as s:
    tenants = s.query(Tenant).all()
```

Each service connects with its own scoped DB user (see `db-grants.sql`).
