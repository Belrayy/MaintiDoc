from mcp.server.mcpserver import MCPServer

from maintidoc.config import settings
from maintidoc.mcp.tools import DemoStore

store = DemoStore(settings.demo_db_path)
mcp = MCPServer("MaintiDoc")


@mcp.tool()
def get_equipment_history(equipment_id: str) -> list[dict]:
    return store.get_history(equipment_id)


@mcp.tool()
def get_open_tickets(equipment_id: str | None = None) -> list[dict]:
    return store.get_open_tickets(equipment_id)


@mcp.tool()
def create_ticket(
    draft_id: str,
    idempotency_key: str,
    trace_id: str,
) -> dict:
    return store.commit_ticket(
        draft_id=draft_id,
        idempotency_key=idempotency_key,
        trace_id=trace_id,
    )


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8001,
        streamable_http_path="/mcp",
    )
