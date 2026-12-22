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
        duration_ms: float | None = None,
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
        if duration_ms is not None:
            event["duration_ms"] = round(duration_ms, 3)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")

    def get_trace(self, trace_id: str) -> list[dict]:
        if not self.path.is_file():
            return []
        events = []
        with self.path.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                event = json.loads(line)
                if event.get("trace_id") == trace_id:
                    events.append(event)
        return events
