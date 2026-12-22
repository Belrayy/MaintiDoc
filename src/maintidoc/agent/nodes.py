from maintidoc.agent.state import AgentState
from maintidoc.generation.citations import validate_citations
from maintidoc.generation.ollama_client import generate_answer
from maintidoc.retrieval.hybrid import hybrid_search


def authenticate_and_authorize(state: AgentState) -> AgentState:
    if not state.get("user_id") or not state.get("roles"):
        raise PermissionError("session invalide")
    return state


def classify_intent(state: AgentState) -> AgentState:
    question = state["question"].lower()
    if any(word in question for word in ("historique", "history")):
        state["intent"] = "history"
    elif "ticket" in question:
        state["intent"] = "create_ticket"
    elif "?" in question:
        state["intent"] = "documentation"
    else:
        state["intent"] = "ambiguous"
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
    return state


def request_human_approval(state: AgentState) -> AgentState:
    state["pending_action"] = {
        "type": "create_ticket",
        "approved": state.get("human_approved", False),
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
