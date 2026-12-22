import hashlib
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class DemoStore:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS equipment (
                    equipment_id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    location TEXT NOT NULL,
                    state TEXT NOT NULL,
                    last_maintenance TEXT
                );
                CREATE TABLE IF NOT EXISTS history (
                    event_id INTEGER PRIMARY KEY,
                    equipment_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    event TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    equipment_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    created_by TEXT NOT NULL,
                    approved_by TEXT NOT NULL,
                    approved_at TEXT NOT NULL,
                    trace_id TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ticket_drafts (
                    draft_id TEXT PRIMARY KEY,
                    equipment_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    description TEXT NOT NULL,
                    draft_hash TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    status TEXT NOT NULL,
                    approved_by TEXT,
                    approved_at TEXT,
                    expires_at TEXT,
                    trace_id TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ticket_actions (
                    action_id INTEGER PRIMARY KEY,
                    draft_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    trace_id TEXT NOT NULL
                );
                """
            )

    def seed(self) -> None:
        with self._connect() as connection:
            connection.executemany(
                "INSERT OR IGNORE INTO equipment VALUES (?, ?, ?, ?, ?)",
                [
                    ("EQ-001", "SAN Switch", "Salle 1", "operational", "2026-01-10"),
                    ("EQ-002", "Storage", "Salle 2", "warning", "2026-02-14"),
                    ("EQ-003", "Controller", "Salle 3", "operational", "2026-03-01"),
                ],
            )

    def get_history(self, equipment_id: str) -> list[dict[str, Any]]:
        self._validate_equipment(equipment_id)
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM history WHERE equipment_id=? ORDER BY occurred_at",
                (equipment_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_open_tickets(self, equipment_id: str | None = None) -> list[dict[str, Any]]:
        if equipment_id:
            self._validate_equipment(equipment_id)
        query = "SELECT * FROM tickets WHERE status IN ('open','in_progress')"
        params: tuple[Any, ...] = ()
        if equipment_id:
            query += " AND equipment_id=?"
            params = (equipment_id,)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def _validate_equipment(self, equipment_id: str) -> None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM equipment WHERE equipment_id=?",
                (equipment_id,),
            ).fetchone()
        if row is None:
            raise KeyError("équipement introuvable")

    def prepare_ticket(
        self,
        *,
        draft_id: str,
        equipment_id: str,
        subject: str,
        description: str,
        created_by: str,
        trace_id: str,
    ) -> dict[str, Any]:
        if not equipment_id or not subject or not description:
            raise ValueError("equipment_id, subject et description sont requis.")
        if len(description) > 4000:
            raise ValueError("description trop longue.")
        draft_hash = hashlib.sha256(
            f"{equipment_id}\0{subject}\0{description}".encode()
        ).hexdigest()
        self._validate_equipment(equipment_id)
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO ticket_drafts VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL, NULL, NULL, ?)",
                (
                    draft_id,
                    equipment_id,
                    subject,
                    description,
                    draft_hash,
                    created_by,
                    trace_id,
                ),
            )
        return self.get_draft(draft_id)

    def get_draft(self, draft_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM ticket_drafts WHERE draft_id=?", (draft_id,)
            ).fetchone()
        if row is None:
            raise KeyError("brouillon introuvable")
        return dict(row)

    def approve_draft(
        self,
        draft_id: str,
        approved_by: str,
        trace_id: str,
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        now = datetime.now(UTC)
        expires = now.timestamp() + ttl_seconds
        with self._connect() as connection:
            connection.execute(
                "UPDATE ticket_drafts SET status='approved', approved_by=?, "
                "approved_at=?, expires_at=? WHERE draft_id=?",
                (
                    approved_by,
                    now.isoformat(),
                    datetime.fromtimestamp(expires, UTC).isoformat(),
                    draft_id,
                ),
            )
            connection.execute(
                "INSERT INTO ticket_actions(draft_id, action, actor, occurred_at, trace_id) "
                "VALUES (?, 'approve', ?, ?, ?)",
                (draft_id, approved_by, now.isoformat(), trace_id),
            )
        return self.get_draft(draft_id)

    def reject_draft(
        self,
        draft_id: str,
        rejected_by: str,
        trace_id: str,
    ) -> dict[str, Any]:
        now = datetime.now(UTC)
        with self._connect() as connection:
            connection.execute(
                "UPDATE ticket_drafts SET status='rejected' WHERE draft_id=?",
                (draft_id,),
            )
            connection.execute(
                "INSERT INTO ticket_actions(draft_id, action, actor, occurred_at, trace_id) "
                "VALUES (?, 'reject', ?, ?, ?)",
                (draft_id, rejected_by, now.isoformat(), trace_id),
            )
        return self.get_draft(draft_id)

    def commit_ticket(
        self,
        *,
        draft_id: str,
        idempotency_key: str,
        trace_id: str,
    ) -> dict[str, Any]:
        if not idempotency_key:
            raise ValueError("idempotency_key est requise.")
        draft = self.get_draft(draft_id)
        if draft["status"] != "approved":
            raise PermissionError("approbation humaine requise")
        if datetime.fromisoformat(draft["expires_at"]) < datetime.now(UTC):
            raise PermissionError("approbation expirée")
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT * FROM tickets WHERE idempotency_key=?", (idempotency_key,)
            ).fetchone()
            if existing:
                return dict(existing)
            ticket_id = f"T-{hashlib.sha256(idempotency_key.encode()).hexdigest()[:12]}"
            connection.execute(
                "INSERT INTO tickets VALUES (?, ?, ?, ?, 'open', ?, ?, ?, ?, ?)",
                (
                    ticket_id,
                    draft["equipment_id"],
                    draft["subject"],
                    draft["description"],
                    idempotency_key,
                    draft["created_by"],
                    draft["approved_by"],
                    draft["approved_at"],
                    trace_id,
                ),
            )
        return self.get_ticket(ticket_id)

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM tickets WHERE ticket_id=?", (ticket_id,)
            ).fetchone()
        if row is None:
            raise KeyError("ticket introuvable")
        return dict(row)
