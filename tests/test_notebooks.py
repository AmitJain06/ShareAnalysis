"""HTTP integration checks, including execution in a real Jupyter kernel."""

import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import nbformat
import uvicorn

from share_analysis_api.main import app
from share_analysis_api.services import notebooks


class NotebookAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.socket = socket.socket()
        cls.socket.bind(("127.0.0.1", 0))
        cls.base_url = f"http://127.0.0.1:{cls.socket.getsockname()[1]}"
        cls.server = uvicorn.Server(uvicorn.Config(app, log_level="critical"))
        cls.thread = threading.Thread(
            target=cls.server.run, kwargs={"sockets": [cls.socket]}, daemon=True
        )
        cls.thread.start()
        cls.addClassCleanup(cls.stop_server)
        for _ in range(100):
            if cls.server.started:
                return
            time.sleep(0.1)
        raise RuntimeError("Test server did not start")

    @classmethod
    def stop_server(cls):
        cls.server.should_exit = True
        cls.thread.join(timeout=5)
        cls.socket.close()

    def request(self, path, method="GET"):
        request = Request(self.base_url + path, method=method)
        try:
            response = urlopen(request, timeout=60)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_demo_executes_and_source_remains_unchanged(self):
        source = notebooks.NOTEBOOKS["share-analysis-demo"]
        before = source.read_bytes()
        status, result = self.request("/notebooks/share-analysis-demo/run", "POST")
        self.assertEqual(status, 200, result)
        self.assertEqual(result["status"], "completed")
        summary = result["cells"][-1]["outputs"][0]["data"]["application/json"]
        self.assertEqual(summary["latest_close"], 108.0)
        self.assertEqual(summary["average_close"], 103.2)
        self.assertEqual(summary["period_change_percent"], 8.0)
        self.assertEqual(source.read_bytes(), before)

    def test_listing_and_unknown_id(self):
        status, result = self.request("/notebooks")
        self.assertEqual(status, 200)
        self.assertIn("share-analysis-demo", result["notebooks"])
        status, _ = self.request("/notebooks/unregistered/run", "POST")
        self.assertEqual(status, 404)

    def run_temporary_notebook(self, code):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.ipynb"
            notebook = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(code)])
            nbformat.write(notebook, path)
            with patch.dict(notebooks.NOTEBOOKS, {"test": path}):
                return self.request("/notebooks/test/run", "POST")

    def test_cell_error_returns_500_without_traceback(self):
        with self.assertLogs("share_analysis_api.routers.notebooks", level="ERROR"):
            status, result = self.run_temporary_notebook("raise ValueError('private detail')")
        self.assertEqual(status, 500)
        self.assertEqual(result, {"detail": "Notebook execution failed"})

    def test_timeout_releases_execution_slot(self):
        with patch.object(notebooks, "CELL_TIMEOUT_SECONDS", 1):
            status, result = self.run_temporary_notebook("import time; time.sleep(10)")
        self.assertEqual(status, 504, result)
        status, result = self.run_temporary_notebook("print('recovered')")
        self.assertEqual(status, 200, result)


if __name__ == "__main__":
    unittest.main()
