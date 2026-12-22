from maintidoc.agent.graph import resume_agent, run_agent
from maintidoc.config import settings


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

    resumed = resume_agent(thread_id, human_approved=True)

    assert resumed["pending_action"] == {
        "type": "create_ticket",
        "approved": True,
    }
