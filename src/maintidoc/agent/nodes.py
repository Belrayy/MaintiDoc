import re

from maintidoc.agent.state import AgentState
from maintidoc.config import settings
from maintidoc.generation.citations import (
    validate_citation_semantics,
    validate_citations,
)
from maintidoc.generation.ollama_client import generate_answer
from maintidoc.mcp.client import MCPClient
from maintidoc.retrieval.hybrid import hybrid_search
from maintidoc.security.auth import Principal
from maintidoc.security.permissions import has_permission


def authenticate_and_authorize(state: AgentState) -> AgentState:
    if not state.get("user_id") or not state.get("roles"):
        raise PermissionError("session invalide")
    return state


def classify_intent(state: AgentState) -> AgentState:
    question = state["question"].lower()
    if any(word in question for word in ("historique", "history")):
        state["intent"] = "history"
    elif any(
        phrase in question
        for phrase in ("tickets ouverts", "liste des tickets", "consulter les tickets")
    ):
        state["intent"] = "tickets"
    elif "ticket" in question:
        state["intent"] = "create_ticket"
    elif "?" in question:
        state["intent"] = "documentation"
    else:
        state["intent"] = "ambiguous"
    equipment = re.search(r"\bEQ-\d+\b", state["question"], re.IGNORECASE)
    if equipment:
        state["equipment_id"] = equipment.group(0).upper()
    return state


def route_tool_call(state: AgentState) -> AgentState:
    principal = Principal(state["user_id"], tuple(state["roles"]))
    if not has_permission(principal, "read_business"):
        raise PermissionError("lecture métier interdite")
    if state.get("intent") == "history":
        state["mcp_tool"] = "history"
    elif state.get("intent") == "tickets":
        state["mcp_tool"] = "tickets"
    else:
        raise ValueError("outil MCP indisponible pour cet intent")
    return state


def execute_tool_call(state: AgentState) -> AgentState:
    client = MCPClient(url=settings.mcp_url)
    tool = state.get("mcp_tool")
    if tool == "history":
        if not state.get("equipment_id"):
            raise ValueError("equipment_id requis pour l'historique")
        rows = client.get_equipment_history(state["equipment_id"])
        source_id = f"mcp:history:{state['equipment_id']}"
    elif tool == "tickets":
        rows = client.get_open_tickets(state.get("equipment_id"))
        source_id = f"mcp:tickets:{state.get('equipment_id') or 'all'}"
    else:
        raise ValueError("outil MCP inconnu")

    content = "\n".join(str(row) for row in rows)
    state["retrieved_evidence"] = [
        {
            "source_id": source_id,
            "document_id": "maintidoc-demo",
            "page": 1,
            "modality": "tool",
            "content": content or "aucune donnée",
        }
    ]
    state["answer"] = {
        "status": "answer",
        "answer": content or "Aucune donnée trouvée.",
        "citations": [
            {
                "source_id": source_id,
                "document_id": "maintidoc-demo",
                "page": 1,
                "excerpt": content[:500],
            }
        ],
        "uncertainties": [],
        "clarification_question": None,
    }
    return state


def retrieve(state: AgentState) -> AgentState:
    if state["intent"] != "documentation":
        state["retrieved_evidence"] = []
        return state
    state["retrieved_evidence"] = [
        item.to_dict()
        for item in hybrid_search(
            query=state["question"],
            records_path=state["records_path"],
            top_k=10,
            user_roles=state["roles"],
        )
    ]
    return state


def assess_evidence(state: AgentState) -> AgentState:
    evidence = state.get("retrieved_evidence", [])
    if not evidence:
        state["clarification_question"] = (
            "Pouvez-vous préciser l'équipement, la page ou le code concerné ?"
        )
    return state


def clarify(state: AgentState) -> AgentState:
    if state.get("clarification_question"):
        state["answer"] = {
            "status": "clarification",
            "answer": state["clarification_question"],
            "citations": [],
            "uncertainties": [],
            "clarification_question": state["clarification_question"],
        }
    return state


def generate(state: AgentState) -> AgentState:
    if state.get("answer"):
        return state
    response = generate_answer(
        state["question"],
        state.get("retrieved_evidence", []),
    )
    state["answer"] = response.model_dump(mode="json")
    return state


def validate_answer(state: AgentState) -> AgentState:
    if not state.get("answer"):
        return state
    from maintidoc.schemas import AnswerResponse

    answer = AnswerResponse.model_validate(state["answer"])
    state["citation_issues"] = validate_citations(
        answer,
        state.get("retrieved_evidence", []),
    )
    if not state.get("mcp_tool"):
        state["citation_issues"].extend(
            validate_citation_semantics(
                answer,
                state.get("retrieved_evidence", []),
            )
        )
    return state


def request_human_approval(state: AgentState) -> AgentState:
    state["pending_action"] = {
        "type": "create_ticket",
        "approved": state.get("human_approved", False),
    }
    return state


def commit_ticket(state: AgentState) -> AgentState:
    if not state.get("human_approved"):
        state["answer"] = {
            "status": "insufficient_evidence",
            "answer": "Création annulée: approbation humaine requise.",
            "citations": [],
            "uncertainties": [],
            "clarification_question": None,
        }
        return state

    draft_id = state.get("draft_id")
    idempotency_key = state.get("idempotency_key")
    if not draft_id or not idempotency_key:
        raise ValueError("draft_id et idempotency_key sont requis.")

    ticket = MCPClient(url=settings.mcp_url).create_ticket(
        draft_id=draft_id,
        idempotency_key=idempotency_key,
        trace_id=state.get("trace_id", "agent"),
    )
    state["pending_action"]["ticket_id"] = ticket.get("ticket_id")
    state["pending_action"]["approved"] = True
    state["answer"] = {
        "status": "answer",
        "answer": f"Ticket créé: {ticket.get('ticket_id')}",
        "citations": [],
        "uncertainties": [],
        "clarification_question": None,
    }
    return state


def finish(state: AgentState) -> AgentState:
    if state.get("citation_issues"):
        state["answer"] = {
            "status": "insufficient_evidence",
            "answer": "Les citations générées n'ont pas pu être vérifiées.",
            "citations": [],
            "uncertainties": state["citation_issues"],
            "clarification_question": None,
        }
    return state
