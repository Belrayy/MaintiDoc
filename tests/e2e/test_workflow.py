from maintidoc.agent.graph import resume_agent, run_agent
from maintidoc.config import settings
from maintidoc.mcp.client import MCPClient
from maintidoc.mcp.tools import DemoStore


def test_human_approval_workflow_persists(monkeypatch, tmp_path):
    monkeypatch.setattr(
        settings,
        "langgraph_db_path",
        str(tmp_path / "checkpoints.sqlite"),
    )
    thread_id = "e2e-ticket"
    initial = run_agent(
        {
            "question": "Créer un ticket pour EQ-001",
            "user_id": "demo",
            "roles": ["technician"],
            "trace_id": thread_id,
            "retry_count": 0,
        },
        thread_id=thread_id,
    )

    assert "pending_action" not in initial

    resumed = resume_agent(thread_id, human_approved=False)

    assert resumed["pending_action"]["approved"] is False


def test_human_approval_creates_ticket_via_mcp(monkeypatch, tmp_path):
    database = tmp_path / "demo.db"
    store = DemoStore(database)
    store.seed()
    store.prepare_ticket(
        draft_id="draft-e2e",
        equipment_id="EQ-001",
        subject="Alerte",
        description="Contrôle requis",
        created_by="tech",
        trace_id="e2e-ticket",
    )
    store.approve_draft("draft-e2e", "supervisor", "e2e-ticket")

    monkeypatch.setattr(
        settings,
        "langgraph_db_path",
        str(tmp_path / "checkpoints.sqlite"),
    )
    monkeypatch.setattr(
        MCPClient,
        "create_ticket",
        lambda self, **kwargs: store.commit_ticket(**kwargs),
    )
    thread_id = "e2e-ticket-commit"
    run_agent(
        {
            "question": "Créer un ticket",
            "user_id": "demo",
            "roles": ["technician"],
            "trace_id": thread_id,
            "retry_count": 0,
            "draft_id": "draft-e2e",
            "idempotency_key": "e2e-idempotency",
        },
        thread_id=thread_id,
    )

    resumed = resume_agent(thread_id, human_approved=True)

    assert resumed["pending_action"]["approved"] is True
    assert resumed["pending_action"]["ticket_id"].startswith("T-")
