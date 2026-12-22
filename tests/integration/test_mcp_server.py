import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from maintidoc.mcp.client import MCPClient
from maintidoc.mcp.tools import DemoStore


def test_mcp_server_http_tool_call(tmp_path):
    database = tmp_path / "demo.db"
    DemoStore(database).seed()
    environment = os.environ.copy()
    environment["DEMO_DB_PATH"] = str(database)
    process = subprocess.Popen(
        [sys.executable, "-m", "maintidoc.mcp.server"],
        cwd=Path(__file__).parents[2],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(150):
            try:
                with socket.create_connection(("127.0.0.1", 8001), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise AssertionError("serveur MCP indisponible")

        result = MCPClient(
            url="http://127.0.0.1:8001/mcp"
        ).get_equipment_history("EQ-001")

        assert result == []
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
