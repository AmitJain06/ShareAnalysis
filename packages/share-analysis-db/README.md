# Share Analysis DB

An independently installable, synchronous PostgreSQL library using SQLAlchemy
and psycopg 3. It has no FastAPI dependency, global connection, or application
imports. Managers, API services, scripts, and notebooks can all use it.

Install from another project:

```powershell
uv add D:/share_market/packages/share-analysis-db
```

Or build a wheel from the repository root:

```powershell
uv build --package share-analysis-db
```

## Use from a manager

```python
from sqlalchemy import text
from share_analysis_db import Database

class AnalysisManager:
    def __init__(self, database: Database):
        self.database = database

    def database_name(self) -> str:
        with self.database.session() as session:
            return session.scalar(text("SELECT current_database()"))

database = Database.from_env()  # Reads DATABASE_URL, no implicit .env loading
try:
    manager = AnalysisManager(database)
    print(manager.database_name())
finally:
    database.dispose()
```

The caller configures environment variables, injects one `Database` per process,
and disposes it during shutdown. Connections are opened only on first use.
`Database.from_url(url)` also accepts a URL directly. Plain `postgresql://` URLs
are normalized to `postgresql+psycopg://` internally.

- `session()` gives a fresh session and closes it on exit. It does **not** auto-commit.
- `transaction()` commits on normal exit and rolls back on exceptions.
- `ping()` returns `True` on a successful `SELECT 1`; database errors propagate.
- `dispose()` releases idle connections. Finish active work before shutdown.
- `Base` is an optional SQLAlchemy declarative base for application-owned models.
- `Database(engine)` accepts an existing SQLAlchemy engine, including SQLite for tests.

For writes, group related operations within one transaction:

```python
with database.transaction() as session:
    session.add(first_model)
    session.add(second_model)
```

Pass the same session to repositories that must participate in the same transaction.
Use SQLAlchemy expressions or bound parameters, such as
`session.execute(text("SELECT :value"), {"value": 42})`; do not interpolate user input.

Pool defaults are 5 connections plus 10 overflow connections, with a 30-second
pool checkout timeout, a 5-second connection timeout, and connection checks on
checkout. These can be configured with keyword arguments to `from_url()`.
Timeouts do not impose a statement execution limit. The library does not create
databases, tables, or migrations. Sessions are not safe to share between threads;
create one per operation. In FastAPI, call this synchronous library from a `def`
route or a worker thread.

From this package directory, run `uv run python -m unittest discover -s tests -v`.
The transaction tests use SQLite. If `DATABASE_URL` is set, an additional read-only
check validates the PostgreSQL connection and bound parameters.

References: [SQLAlchemy sessions](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
and [PostgreSQL driver](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.psycopg).
