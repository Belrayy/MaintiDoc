from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph

from maintidoc.agent.nodes import (
    assess_evidence,
    authenticate_and_authorize,
    clarify,
    classify_intent,
    commit_ticket,
    execute_tool_call,
    finish,
    generate,
    request_human_approval,
    retrieve,
    route_tool_call,
    validate_answer,
)
from maintidoc.agent.state import AgentState


def build_graph(checkpointer=None):
    graph = StateGraph(AgentState)
    graph.add_node("authenticate_and_authorize", authenticate_and_authorize)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("retrieve", retrieve)
    graph.add_node("assess_evidence", assess_evidence)
    graph.add_node("clarify", clarify)
    graph.add_node("generate", generate)
    graph.add_node("validate_answer", validate_answer)
    graph.add_node("request_human_approval", request_human_approval)
    graph.add_node("commit_ticket", commit_ticket)
    graph.add_node("route_tool_call", route_tool_call)
    graph.add_node("execute_tool_call", execute_tool_call)
    graph.add_node("finish", finish)

    graph.set_entry_point("authenticate_and_authorize")
    graph.add_edge("authenticate_and_authorize", "classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        lambda state: (
            "request_human_approval"
            if state.get("intent") == "create_ticket"
            else "route_tool_call"
            if state.get("intent") in {"history", "tickets"}
            else "retrieve"
        ),
        {
            "request_human_approval": "request_human_approval",
            "route_tool_call": "route_tool_call",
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
    graph.add_edge("request_human_approval", "commit_ticket")
    graph.add_edge("commit_ticket", "finish")
    graph.add_edge("route_tool_call", "execute_tool_call")
    graph.add_edge("execute_tool_call", "validate_answer")
    graph.add_edge("finish", END)
    return graph.compile(
        checkpointer=checkpointer,
        interrupt_before=["request_human_approval"],
    )


def run_agent(state: AgentState, thread_id: str | None = None) -> AgentState:
    from maintidoc.config import settings

    with SqliteSaver.from_conn_string(settings.langgraph_db_path) as saver:
        graph = build_graph(saver)
        config = {
            "configurable": {
                "thread_id": thread_id or state.get("trace_id") or "default",
            }
        }
        return graph.invoke(state, config)


def resume_agent(
    thread_id: str,
    *,
    human_approved: bool,
) -> AgentState:
    from maintidoc.config import settings

    with SqliteSaver.from_conn_string(settings.langgraph_db_path) as saver:
        graph = build_graph(saver)
        config = {"configurable": {"thread_id": thread_id}}
        graph.update_state(config, {"human_approved": human_approved})
        return graph.invoke(None, config)
