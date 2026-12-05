"""Execute explicitly registered, trusted project notebooks."""

from pathlib import Path
from threading import Lock
from typing import Any

import nbformat
from nbclient import NotebookClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NOTEBOOKS = {
    "share-analysis-demo": PROJECT_ROOT / "notebooks" / "share_analysis_demo.ipynb",
    "agentic-open-api-demo": PROJECT_ROOT / "notebooks" / "agentic_open_api_demo.ipynb",
}
CELL_TIMEOUT_SECONDS = 120
_execution_lock = Lock()


class NotebookBusyError(Exception):
    """The API process is already running a notebook."""


def execute_notebook(notebook_id: str) -> list[dict[str, Any]]:
    """Run a fresh kernel and return code-cell outputs without modifying the file."""
    path = NOTEBOOKS[notebook_id]
    if not _execution_lock.acquire(blocking=False):
        raise NotebookBusyError
    try:
        notebook = nbformat.read(path, as_version=4)
        client = NotebookClient(
            notebook,
            kernel_name="python3",
            timeout=CELL_TIMEOUT_SECONDS,
            startup_timeout=30,
            allow_errors=False,
            resources={"metadata": {"path": str(PROJECT_ROOT)}},
        )
        client.execute()
        return [
            {"cell_index": index, "outputs": list(cell.get("outputs", []))}
            for index, cell in enumerate(notebook.cells)
            if cell.cell_type == "code"
        ]
    finally:
        _execution_lock.release()
