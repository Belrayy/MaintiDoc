from maintidoc.mcp.tools import DemoStore


class MCPClient:
    def __init__(self, store: DemoStore):
        self.store = store

    def get_equipment_history(self, equipment_id: str) -> list[dict]:
        return self.store.get_history(equipment_id)

    def get_open_tickets(self, equipment_id: str | None = None) -> list[dict]:
        return self.store.get_open_tickets(equipment_id)
