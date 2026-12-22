import anyio
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from maintidoc.mcp.tools import DemoStore


class MCPClient:
    def __init__(self, store: DemoStore | None = None, url: str | None = None):
        self.store = store
        self.url = url

    def _call_tool(self, name: str, arguments: dict) -> object:
        if self.store is not None:
            if name == "get_equipment_history":
                return self.store.get_history(arguments["equipment_id"])
            if name == "get_open_tickets":
                return self.store.get_open_tickets(arguments.get("equipment_id"))
            if name == "create_ticket":
                return self.store.commit_ticket(
                    draft_id=arguments["draft_id"],
                    idempotency_key=arguments["idempotency_key"],
                    trace_id=arguments["trace_id"],
                )
            raise ValueError("outil MCP inconnu")

        if not self.url:
            raise RuntimeError("MCP_URL doit être configuré.")

        async def request():
            async with (
                streamable_http_client(self.url) as (read_stream, write_stream),
                ClientSession(read_stream, write_stream) as session,
            ):
                await session.initialize()
                result = await session.call_tool(name, arguments)
                if result.is_error:
                    raise RuntimeError("outil MCP en erreur")
                structured = result.structured_content
                if isinstance(structured, dict) and "result" in structured:
                    return structured["result"]
                return structured

        return anyio.run(request)

    def get_equipment_history(self, equipment_id: str) -> list[dict]:
        return self._call_tool(
            "get_equipment_history",
            {"equipment_id": equipment_id},
        )

    def get_open_tickets(self, equipment_id: str | None = None) -> list[dict]:
        arguments = {}
        if equipment_id:
            arguments["equipment_id"] = equipment_id
        return self._call_tool("get_open_tickets", arguments)

    def create_ticket(
        self,
        *,
        draft_id: str,
        idempotency_key: str,
        trace_id: str,
    ) -> dict:
        return self._call_tool(
            "create_ticket",
            {
                "draft_id": draft_id,
                "idempotency_key": idempotency_key,
                "trace_id": trace_id,
            },
        )
