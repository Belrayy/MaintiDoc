from typing import Any, Literal, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    user_id: str
    roles: list[str]
    intent: Literal["documentation", "history", "tickets", "create_ticket", "ambiguous"]
    retrieved_evidence: list[dict[str, Any]]
    answer: dict[str, Any] | None
    citation_issues: list[str]
    uncertainties: list[str]
    clarification_question: str | None
    pending_action: dict[str, Any] | None
    human_approved: bool
    retry_count: int
    trace_id: str
    records_path: str
    equipment_id: str | None
    mcp_tool: Literal["history", "tickets"] | None
    draft_id: str | None
    idempotency_key: str | None
