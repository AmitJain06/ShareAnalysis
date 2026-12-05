# Share Analysis API

A Python API project built with FastAPI and managed with uv.

## Requirements

- Python 3.13 or newer (the project defaults to 3.13)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

## Run locally

From the project directory:

```powershell
uv sync --locked
uv run uvicorn share_analysis_api.main:app --reload
```

The server runs at http://127.0.0.1:8000. Stop it with Ctrl+C.

- `GET /` — service information
- `GET /health` — liveness response: `{"status": "ok"}`
- `GET /notebooks` — registered notebook IDs
- `POST /notebooks/share-analysis-demo/run` — execute the sample notebook
- `GET /options/expiries` — stored NIFTY expiries from today through the next 3 calendar months
- `GET /options/chain/{expiry_date}` — latest stored daily option chain grouped by strike
- `/docs` — interactive Swagger documentation
- `/redoc` — alternative API documentation
- `/openapi.json` — OpenAPI schema

To run without development reload:

```powershell
uv run uvicorn share_analysis_api.main:app --host 127.0.0.1 --port 8000
```

## Admin web app

The Angular/PrimeNG admin UI lives in `share-analysis-admin/`. It uses a
responsive top navigation bar without a sidebar. Start the API from the repo
root first:

```powershell
uv run --env-file .env uvicorn share_analysis_api.main:app --reload
```

Then start the UI in a second terminal:

```powershell
cd share-analysis-admin
npm install
npm start
```

Open http://localhost:4200. The overview values are sample data until the UI is
connected to the API. See [the admin app guide](share-analysis-admin/README.md).

## Project structure

```text
share_analysis_api/
    __init__.py
    main.py           # FastAPI application
    routers/
        __init__.py
        health.py     # Liveness endpoint
        notebooks.py  # Notebook API endpoints
    services/
        __init__.py
        notebooks.py  # Registered notebook execution
        options.py    # Expiry and option-chain DB queries
    market_data/
        models.py     # NSE NIFTY option database tables
        nse_bhavcopy.py # NSE daily import pipeline
packages/
    share-analysis-db/ # Independent PostgreSQL library
    agentic-open-api/  # Independent OpenAI-compatible chat client
share-analysis-admin/ # Angular and PrimeNG admin UI
notebooks/
    share_analysis_demo.ipynb
tests/
    test_notebooks.py # HTTP and kernel integration checks
pyproject.toml         # Project metadata and dependencies
uv.lock               # Reproducible dependency versions
```

Add route modules under `share_analysis_api/routers/` and register their routers
in `main.py`. The project includes service and health routes plus notebook
execution. Live market data integrations can be added as requirements are defined.

## Run a notebook through the API

The sample is `notebooks/share_analysis_demo.ipynb`. Open it in a notebook editor
(for example, VS Code with the Jupyter extension) and select the project's
`.venv` Python interpreter to run it interactively.

With the API running, execute it from PowerShell:

```powershell
$result = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/notebooks/share-analysis-demo/run
$result | ConvertTo-Json -Depth 10
```

The response contains `notebook_id`, `status: "completed"`, and code-cell outputs
in `cells`. The demo's final output has an `application/json` object containing
`symbol: "DEMO"`, `latest_close: 108.0`, `average_close: 103.2`, and
`period_change_percent: 8.0`. These are fictional sample prices.

Each request starts a fresh Python kernel and waits for execution to finish.
Execution runs in a worker thread so the API event loop stays responsive.
The working directory is the project root; the source notebook is not overwritten.
There is a 30-second timeout **per code cell**, not for the entire request.
Only one notebook runs at a time per API process; another simultaneous run
returns HTTP 503. Unknown IDs return 404, cell timeouts return 504, and execution
failures return 500 with details logged on the server.

To add another notebook, place it under `notebooks/` and add its ID and path to
`NOTEBOOKS` in `share_analysis_api/services/notebooks.py`. The API accepts registered
IDs, not uploaded code or file paths. Notebooks run with the server's filesystem
and network permissions: register only trusted code. This local starter has no
authentication; add authentication before exposing notebook execution publicly.

Execution uses [NBClient](https://nbclient.readthedocs.io/en/latest/client.html).

Run the HTTP integration checks (these start real Python notebook kernels):

```powershell
uv run python -m unittest discover -s tests -v
```

## Import NSE daily NIFTY options

The NSE F&O UDiFF bhavcopy has one end-of-day row for each listed NIFTY option
contract. Import every available report from the previous year (all strikes and
expiries) into PostgreSQL:

```powershell
$endDate = (Get-Date).AddDays(-1).ToString('yyyy-MM-dd')
$startDate = (Get-Date).AddYears(-1).ToString('yyyy-MM-dd')
uv run --env-file .env import-nse-nifty-options --from-date $startDate --to-date $endDate --skip-imported
```

The importer creates `nse_nifty_option_bhavcopy` and `nse_bhavcopy_imports`.
Each row has `trade_date` and timezone-aware `trade_time`. Historical rows are
assigned the NSE end-of-day snapshot time, 15:40 IST; for a report imported on
the current IST date, `trade_time` records when the data was pulled. It also
stores OHLC, last and previous close, underlying and settlement prices,
strike and expiry, traded volume and value, transaction count, open interest,
instrument identifiers, lot size, and the remaining source metadata. Rows are
upserted by trade date and instrument ID, so rerunning the command safely fills
gaps and refreshes existing days. Dates with no NSE report (weekends/holidays)
are skipped. If NSE or the network is unavailable, the importer stops and logs
which date failed; resume by rerunning it.

Existing database setup: apply `migrations/001_add_nifty_option_trade_time.sql`
once to set the existing backfill rows to 15:40 IST. New databases get this
column automatically when the importer creates its tables.

This source is daily end-of-day data and does not include 15-minute candles or
historical bid/ask/Greeks. The importer only stores NIFTY CE/PE option rows from
the NSE F&O report. NSE report archive naming follows its published daily F&O
UDiFF bhavcopy listings at [NSE All Reports](https://www.nseindia.com/all-reports-derivatives).

## Option chain API

Start the API with database configuration loaded:

```powershell
uv run --env-file .env uvicorn share_analysis_api.main:app --reload
```

`GET /options/expiries` lists expiry dates available in the database from today
through three calendar months ahead. The optional `months_ahead` query parameter
accepts 1–12 and defaults to 3. `GET /options/chain/2026-12-10` returns the
latest saved daily snapshot for that expiry, with call and put records grouped
at each strike and the `snapshot_date` and `snapshot_time`. The snapshot time is
15:40 IST for the historical backfill, and is the import time for a same-day
report. The chain endpoint returns HTTP 404 if no rows exist for the expiry;
database routes return HTTP 503 when `DATABASE_URL` is not configured.

## Dependencies

### Independent PostgreSQL library

`packages/share-analysis-db` is a separate installable library, exposed as
`share_analysis_db`. It depends on SQLAlchemy and psycopg, with no FastAPI imports.
The API project consumes it through the uv workspace, so `uv sync --locked`
installs it automatically. See its [usage guide](packages/share-analysis-db/README.md)
for session, transaction, and manager integration examples.

`packages/agentic-open-api` is an independent sync and async client library for
OpenAI-compatible Chat Completions providers, configured for Gemini by default.
Set `AGENTIC_API_KEY` and optionally `AGENTIC_PROVIDER`, `AGENTIC_BASE_URL`, and
`AGENTIC_MODEL` in the environment or local `.env`; the library loads `.env` from
the process working directory when creating a client. See its
[usage guide](packages/agentic-open-api/README.md) and
[example](examples/openai_response.py). The library is available through the uv
workspace, but the API does not make OpenAI requests until application code uses it.

The connection is configured through `DATABASE_URL`. The local `.env` contains
the development connection; `.env` is ignored by Git. On a fresh checkout,
copy `.env.example` to `.env` and set the password. The trailing backslash from
the supplied URL is not part of the database name.

Run the standalone manager example:

```powershell
uv run --env-file .env python examples/database_manager.py
```

It performs a read-only connection check and prints the current database name.
The library does not create the database or modify its schema. API startup does
not require PostgreSQL; managers receive a `Database` object through their
constructor. Load `.env` explicitly when running a process that uses the database:

```powershell
uv run --env-file .env uvicorn share_analysis_api.main:app --reload
```

Run library tests (includes a read-only PostgreSQL check when `.env` is loaded):

```powershell
uv run --env-file .env python -m unittest discover -s packages/share-analysis-db/tests -v
```

Omit `--env-file .env` to run the unit tests without local database configuration.

### Add dependencies

```powershell
uv add package-name
uv add --dev package-name
```

Commit `pyproject.toml`, `.python-version`, and `uv.lock` to version control.
The local `.venv` directory is ignored.

References: [FastAPI](https://fastapi.tiangolo.com/tutorial/first-steps/) and
[uv projects](https://docs.astral.sh/uv/guides/projects/).
