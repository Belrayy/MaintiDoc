from maintidoc.agent.graph import resume_agent, run_agent
from maintidoc.config import settings


def test_graph_checkpoint_persists_and_resumes(monkeypatch, tmp_path):
    monkeypatch.setattr(
        settings,
        "langgraph_db_path",
        str(tmp_path / "checkpoints.sqlite"),
    )
    initial = run_agent(
        {
            "question": "Créer un ticket",
            "user_id": "demo",
            "roles": ["technician"],
            "trace_id": "persist-test",
            "retry_count": 0,
        },
        thread_id="persist-test",
    )

    assert "pending_action" not in initial

    resumed = resume_agent(
        "persist-test",
        human_approved=False,
    )

    assert resumed["pending_action"]["approved"] is False
