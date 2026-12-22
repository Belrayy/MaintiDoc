import json
import tempfile
from pathlib import Path
from time import perf_counter
from typing import Annotated
from uuid import uuid4

import torch
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from maintidoc.agent.graph import run_agent
from maintidoc.config import resolve_device, settings
from maintidoc.ingestion.pipeline import process_pdf
from maintidoc.mcp.tools import DemoStore
from maintidoc.security.audit import AuditLogger
from maintidoc.security.auth import (
    VALID_ROLES,
    Principal,
    create_token,
    verify_password,
    verify_token,
)
from maintidoc.security.paths import (
    resolve_asset_path,
    resolve_records_path,
)
from maintidoc.security.permissions import can_read_document, has_permission

router = APIRouter()
store = DemoStore(settings.demo_db_path)
audit = AuditLogger(settings.audit_log_path)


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


class CommitRequest(BaseModel):
    idempotency_key: str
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


@router.get("/health/gpu")
def gpu_health() -> dict:
    resolved = resolve_device(settings.maintidoc_device)
    return {
        "cuda_available": torch.cuda.is_available(),
        "device_count": torch.cuda.device_count(),
        "configured_device": settings.maintidoc_device,
        "resolved_device": resolved,
    }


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
    try:
        records_path = resolve_records_path(
            request.records_path,
            settings.processed_dir,
        )
    except (PermissionError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, "chemin de records invalide") from exc
    started = perf_counter()
    trace_id = str(uuid4())
    state = run_agent(
        {
            "question": request.question,
            "user_id": principal.user_id,
            "roles": list(principal.roles),
            "records_path": str(records_path),
            "trace_id": trace_id,
            "retry_count": 0,
        }
    )
    answer = state.get("answer") or {"status": "insufficient_evidence"}
    answer["trace_id"] = trace_id
    audit.log(
        user_id=principal.user_id,
        action="chat",
        resource="documents",
        result=answer["status"],
        trace_id=trace_id,
        duration_ms=(perf_counter() - started) * 1000,
    )
    return answer


@router.get("/traces/{trace_id}")
def get_trace(
    trace_id: str,
    principal: Annotated[Principal, Depends(current_principal)],
) -> list[dict]:
    if not has_permission(principal, "read_business"):
        raise HTTPException(403, "permission insuffisante")
    return audit.get_trace(trace_id)


@router.get("/metrics")
def metrics() -> dict:
    return audit.summary()


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard() -> str:
    summary = audit.summary()
    return (
        "<!doctype html><html><head><title>MaintiDoc observabilité</title>"
        "<style>body{font-family:sans-serif;margin:2rem}"
        "table{border-collapse:collapse}td,th{padding:.5rem;border:1px solid #ccc}"
        "</style></head><body><h1>MaintiDoc observabilité</h1>"
        "<table><tr><th>Mesure</th><th>Valeur</th></tr>"
        f"<tr><td>Requêtes mesurées</td><td>{summary['count']}</td></tr>"
        f"<tr><td>Latence moyenne (ms)</td><td>{summary['average_ms']:.2f}</td></tr>"
        f"<tr><td>p50 (ms)</td><td>{summary['p50_ms']:.2f}</td></tr>"
        f"<tr><td>p95 (ms)</td><td>{summary['p95_ms']:.2f}</td></tr>"
        "</table><h2>Actions</h2><pre>"
        f"{json.dumps(summary['actions'], ensure_ascii=False, indent=2)}"
        "</pre></body></html>"
    )


@router.get("/sources/{source_id}")
def get_source(
    source_id: str,
    records_path: str,
    principal: Annotated[Principal, Depends(current_principal)],
) -> FileResponse:
    trace_id = str(uuid4())
    try:
        records = resolve_records_path(records_path, settings.processed_dir)
    except (PermissionError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, "chemin de records invalide") from exc
    record = None
    try:
        with records.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                candidate = json.loads(line)
                if candidate.get("element_id") == source_id:
                    record = candidate
                    break
    except (json.JSONDecodeError, OSError) as exc:
        raise HTTPException(400, "records JSONL invalide") from exc
    if record is None:
        raise HTTPException(404, "source introuvable")
    if not can_read_document(principal, record.get("acl_roles", [])):
        audit.log(
            user_id=principal.user_id,
            action="read_source",
            resource=source_id,
            result="forbidden",
            trace_id=trace_id,
        )
        raise HTTPException(403, "source interdite")
    asset_path = record.get("asset_path")
    if not asset_path:
        raise HTTPException(404, "fichier source absent")
    try:
        resolved = resolve_asset_path(
            asset_path,
            settings.processed_dir,
        )
    except (PermissionError, FileNotFoundError) as exc:
        raise HTTPException(400, "asset invalide") from exc
    audit.log(
        user_id=principal.user_id,
        action="read_source",
        resource=source_id,
        result="allowed",
        trace_id=trace_id,
    )
    return FileResponse(resolved)


@router.post("/documents/ingest")
async def ingest_document(
    upload: Annotated[UploadFile, File()],
    acl_roles: Annotated[str, Form()] = "technician,supervisor",
    principal: Annotated[Principal, Depends(current_principal)] = None,
) -> dict:
    if not has_permission(principal, "admin_documents"):
        raise HTTPException(403, "permission insuffisante")
    filename = upload.filename or ""
    content_type = upload.content_type or ""
    if Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(400, "extension PDF requise")
    if content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(400, "type PDF requis")
    content = await upload.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "PDF trop volumineux")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "fichier PDF invalide")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as file:
            file.write(content)
            temp_path = Path(file.name)
        roles = list(
            dict.fromkeys(
                role.strip()
                for role in acl_roles.split(",")
                if role.strip()
            )
        )
        if not roles or not set(roles) <= VALID_ROLES:
            raise HTTPException(400, "rôles ACL invalides")
        return process_pdf(
            temp_path,
            output_dir=settings.processed_dir,
            acl_roles=roles,
        )
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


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


@router.get("/equipment/{equipment_id}/history")
def equipment_history(
    equipment_id: str,
    principal: Annotated[Principal, Depends(current_principal)],
) -> list[dict]:
    if not has_permission(principal, "read_business"):
        raise HTTPException(403, "permission insuffisante")
    return store.get_history(equipment_id)


@router.get("/tickets/open")
def open_tickets(
    equipment_id: str | None = None,
    principal: Annotated[Principal, Depends(current_principal)] = None,
) -> list[dict]:
    if not has_permission(principal, "read_business"):
        raise HTTPException(403, "permission insuffisante")
    return store.get_open_tickets(equipment_id)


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


@router.post("/tickets/{draft_id}/commit")
def commit_draft(
    draft_id: str,
    request: CommitRequest,
    principal: Annotated[Principal, Depends(current_principal)],
) -> dict:
    if not has_permission(principal, "approve_ticket"):
        raise HTTPException(403, "approbation requise")
    return store.commit_ticket(
        draft_id=draft_id,
        idempotency_key=request.idempotency_key,
        trace_id=request.trace_id,
    )
