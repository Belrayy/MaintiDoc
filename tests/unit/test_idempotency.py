from maintidoc.mcp.tools import DemoStore


def test_ticket_commit_is_idempotent(tmp_path):
    store = DemoStore(tmp_path / "demo.db")
    store.seed()
    store.prepare_ticket(
        draft_id="draft-1",
        equipment_id="EQ-001",
        subject="Panne",
        description="Contrôle requise",
        created_by="tech",
        trace_id="trace",
    )
    store.approve_draft("draft-1", "supervisor", "trace")

    first = store.commit_ticket(
        draft_id="draft-1",
        idempotency_key="same-request",
        trace_id="trace",
    )
    second = store.commit_ticket(
        draft_id="draft-1",
        idempotency_key="same-request",
        trace_id="trace",
    )

    assert first["ticket_id"] == second["ticket_id"]
    assert len(store.get_open_tickets("EQ-001")) == 1
