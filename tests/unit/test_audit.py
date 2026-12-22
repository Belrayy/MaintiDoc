from maintidoc.security.audit import AuditLogger


def test_audit_trace_is_retrievable(tmp_path):
    audit = AuditLogger(tmp_path / "audit.jsonl")
    audit.log(
        user_id="demo",
        action="chat",
        resource="documents",
        result="answer",
        trace_id="trace-1",
        duration_ms=12.345,
    )

    events = audit.get_trace("trace-1")

    assert len(events) == 1
    assert events[0]["duration_ms"] == 12.345


def test_audit_summary_calculates_percentiles(tmp_path):
    audit = AuditLogger(tmp_path / "audit.jsonl")
    for duration in (10, 20, 30, 40):
        audit.log(
            user_id="demo",
            action="chat",
            resource="documents",
            result="answer",
            trace_id="trace",
            duration_ms=duration,
        )

    summary = audit.summary()

    assert summary["count"] == 4
    assert summary["p50_ms"] == 25.0
    assert summary["p95_ms"] == 38.5
