import json
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from maintidoc.agent.graph import run_agent
from maintidoc.config import settings
from maintidoc.mcp.tools import DemoStore
from maintidoc.security.auth import (
    Principal,
    create_token,
    verify_password,
    verify_token,
)
from maintidoc.security.permissions import has_permission

router = APIRouter()
store = DemoStore(settings.demo_db_path)


class LoginRequest(BaseModel):
    user_id: str
    password: str


class ChatRequest(BaseModel):
    question: str
    records_path: str


class DraftRequest(BaseModel):
    draft_id: str
    equipment_id: str
    subject: str
    description: str
    trace_id: str


def current_principal(authorization: Annotated[str | None, Header()] = None) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "jeton requis")
    try:
        return verify_token(authorization.removeprefix("Bearer "))
    except ValueError as exc:
        raise HTTPException(401, "jeton invalide") from exc


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/auth/login")
def login(request: LoginRequest) -> dict:
    if not settings.demo_users_json or not settings.demo_password_hash:
        raise HTTPException(503, "authentification de démonstration non configurée")
    users = json.loads(settings.demo_users_json)
    user = users.get(request.user_id)
    if not user or not verify_password(request.password, settings.demo_password_hash):
        raise HTTPException(401, "identifiants invalides")
    principal = Principal(request.user_id, tuple(user["roles"]))
    return {"access_token": create_token(principal), "token_type": "bearer"}


@router.post("/chat")
def chat(
    request: ChatRequest,
    principal: Annotated[Principal, Depends(current_principal)],
) -> dict:
    state = run_agent(
        {
            "question": request.question,
            "user_id": principal.user_id,
            "roles": list(principal.roles),
            "records_path": request.records_path,
            "trace_id": "api",
            "retry_count": 0,
        }
    )
    return state.get("answer") or {"status": "insufficient_evidence"}


@router.post("/tickets/drafts")
def create_draft(
    request: DraftRequest,
    principal: Annotated[Principal, Depends(current_principal)],
) -> dict:
    if not has_permission(principal, "prepare_ticket"):
        raise HTTPException(403, "permission insuffisante")
    return store.prepare_ticket(
        draft_id=request.draft_id,
        equipment_id=request.equipment_id,
        subject=request.subject,
        description=request.description,
        created_by=principal.user_id,
        trace_id=request.trace_id,
    )


@router.post("/tickets/{draft_id}/approve")
def approve_draft(
    draft_id: str,
    trace_id: str,
    principal: Annotated[Principal, Depends(current_principal)],
) -> dict:
    if not has_permission(principal, "approve_ticket"):
        raise HTTPException(403, "approbation interdite")
    return store.approve_draft(draft_id, principal.user_id, trace_id)


@router.post("/tickets/{draft_id}/reject")
def reject_draft(
    draft_id: str,
    trace_id: str,
    principal: Annotated[Principal, Depends(current_principal)],
) -> dict:
    if not has_permission(principal, "approve_ticket"):
        raise HTTPException(403, "approbation interdite")
    return store.reject_draft(draft_id, principal.user_id, trace_id)
