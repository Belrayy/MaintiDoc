from langgraph.graph import END, StateGraph

from maintidoc.agent.nodes import (
    assess_evidence,
    authenticate_and_authorize,
    clarify,
    classify_intent,
    finish,
    generate,
    request_human_approval,
    retrieve,
    validate_answer,
)
from maintidoc.agent.state import AgentState


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("authenticate_and_authorize", authenticate_and_authorize)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("retrieve", retrieve)
    graph.add_node("assess_evidence", assess_evidence)
    graph.add_node("clarify", clarify)
    graph.add_node("generate", generate)
    graph.add_node("validate_answer", validate_answer)
    graph.add_node("request_human_approval", request_human_approval)
    graph.add_node("finish", finish)

    graph.set_entry_point("authenticate_and_authorize")
    graph.add_edge("authenticate_and_authorize", "classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        lambda state: (
            "request_human_approval"
            if state.get("intent") == "create_ticket"
            else "retrieve"
        ),
        {
            "request_human_approval": "request_human_approval",
            "retrieve": "retrieve",
        },
    )
    graph.add_edge("retrieve", "assess_evidence")
    graph.add_conditional_edges(
        "assess_evidence",
        lambda state: "clarify" if state.get("clarification_question") else "generate",
        {"clarify": "clarify", "generate": "generate"},
    )
    graph.add_edge("clarify", "finish")
    graph.add_edge("generate", "validate_answer")
    graph.add_edge("validate_answer", "finish")
    graph.add_edge("request_human_approval", "finish")
    graph.add_edge("finish", END)
    return graph.compile(interrupt_before=["request_human_approval"])


def run_agent(state: AgentState) -> AgentState:
    return build_graph().invoke(state)
