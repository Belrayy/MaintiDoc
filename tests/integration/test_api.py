from fastapi.testclient import TestClient

from maintidoc.api.main import app


def test_health_endpoint():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_and_dashboard_endpoints():
    client = TestClient(app)

    metrics = client.get("/metrics")
    dashboard = client.get("/dashboard")

    assert metrics.status_code == 200
    assert {"count", "p50_ms", "p95_ms"} <= metrics.json().keys()
    assert dashboard.status_code == 200
    assert "MaintiDoc observabilité" in dashboard.text
