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

    def summary(self) -> dict:
        if not self.path.is_file():
            return {
                "count": 0,
                "average_ms": 0.0,
                "p50_ms": 0.0,
                "p95_ms": 0.0,
                "actions": {},
            }
        durations = []
        actions = {}
        with self.path.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                event = json.loads(line)
                duration = event.get("duration_ms")
                if isinstance(duration, (int, float)):
                    durations.append(float(duration))
                action = event.get("action", "unknown")
                actions[action] = actions.get(action, 0) + 1
        durations.sort()
        return {
            "count": len(durations),
            "average_ms": (
                sum(durations) / len(durations) if durations else 0.0
            ),
            "p50_ms": _percentile(durations, 50),
            "p95_ms": _percentile(durations, 95),
            "actions": actions,
        }


def _percentile(values: list[float], percentile: int) -> float:
    if not values:
        return 0.0
    position = (len(values) - 1) * percentile / 100
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    fraction = position - lower
    return values[lower] + (values[upper] - values[lower]) * fraction
