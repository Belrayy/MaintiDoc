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
