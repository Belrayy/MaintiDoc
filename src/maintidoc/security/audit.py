import json
from datetime import UTC, datetime
from pathlib import Path


class AuditLogger:
    def __init__(self, path: str | Path = "data/audit.jsonl"):
        self.path = Path(path)

    def log(
        self,
        *,
        user_id: str,
        action: str,
        resource: str,
        result: str,
        trace_id: str,
    ) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "result": result,
            "trace_id": trace_id,
        }
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
