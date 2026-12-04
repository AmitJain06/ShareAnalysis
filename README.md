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
pyproject.toml         # Project metadata and dependencies
uv.lock               # Reproducible dependency versions
```

Add route modules under `share_analysis_api/routers/` and register their routers
in `main.py`. This starter contains service and health routes; share analysis
features and market data integrations can be added as requirements are defined.

## Dependencies

```powershell
uv add package-name
uv add --dev package-name
```

Commit `pyproject.toml`, `.python-version`, and `uv.lock` to version control.
The local `.venv` directory is ignored.

References: [FastAPI](https://fastapi.tiangolo.com/tutorial/first-steps/) and
[uv projects](https://docs.astral.sh/uv/guides/projects/).
