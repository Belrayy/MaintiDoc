from maintidoc.config import settings
from maintidoc.mcp.tools import DemoStore

store = DemoStore(settings.demo_db_path)
store.seed()
print(f"Base fictive initialisée: {settings.demo_db_path}")
