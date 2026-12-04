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
- `/docs` — interactive Swagger documentation
- `/redoc` — alternative API documentation
- `/openapi.json` — OpenAPI schema

To run without development reload:

```powershell
uv run uvicorn share_analysis_api.main:app --host 127.0.0.1 --port 8000
```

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

## Dependencies

```powershell
uv add package-name
uv add --dev package-name
```

Commit `pyproject.toml`, `.python-version`, and `uv.lock` to version control.
The local `.venv` directory is ignored.

References: [FastAPI](https://fastapi.tiangolo.com/tutorial/first-steps/) and
[uv projects](https://docs.astral.sh/uv/guides/projects/).
