"""API endpoints for registered notebooks."""

import logging
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from nbclient.exceptions import CellExecutionError, CellTimeoutError
from pydantic import BaseModel

from share_analysis_api.services.notebooks import (
    NOTEBOOKS,
    NotebookBusyError,
    execute_notebook,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/notebooks", tags=["Notebooks"])


class NotebookList(BaseModel):
    notebooks: list[str]


class CellOutput(BaseModel):
    cell_index: int
    outputs: list[dict[str, Any]]


class NotebookResult(BaseModel):
    notebook_id: str
    status: Literal["completed"]
    cells: list[CellOutput]


@router.get("", response_model=NotebookList)
def list_notebooks() -> NotebookList:
    """List notebooks that the server is configured to execute."""
    return NotebookList(notebooks=sorted(NOTEBOOKS))


@router.post(
    "/{notebook_id}/run",
    response_model=NotebookResult,
    responses={
        404: {"description": "Unknown notebook"},
        500: {"description": "Notebook execution failed"},
        503: {"description": "A notebook is already running in this API process"},
        504: {"description": "Notebook cell exceeded its execution timeout"},
    },
)
def run_notebook(notebook_id: str) -> NotebookResult:
    """Execute a registered notebook and wait for its outputs."""
    if notebook_id not in NOTEBOOKS:
        raise HTTPException(status_code=404, detail="Unknown notebook")
    try:
        cells = execute_notebook(notebook_id)
    except NotebookBusyError as exc:
        raise HTTPException(status_code=503, detail="A notebook is already running") from exc
    except CellTimeoutError as exc:
        raise HTTPException(status_code=504, detail="Notebook cell execution timed out") from exc
    except CellExecutionError as exc:
        logger.exception("Notebook %s failed", notebook_id)
        raise HTTPException(status_code=500, detail="Notebook execution failed") from exc
    except Exception as exc:
        logger.exception("Could not execute notebook %s", notebook_id)
        raise HTTPException(status_code=500, detail="Could not execute notebook") from exc
    return NotebookResult(notebook_id=notebook_id, status="completed", cells=cells)
