from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_app_container, get_db
from app.schemas.security import (
    ApprovalResponse,
    AuditLogResponse,
    SandboxRunRequest,
    SandboxRunResponse,
    SecretCreate,
    SecretMetaResponse,
)
from app.services.factory import ServiceFactory

router = APIRouter()


@router.get("/approvals", response_model=list[ApprovalResponse])
async def list_approvals(db=Depends(get_db), container=Depends(get_app_container)):
    items = await ServiceFactory(db, container).security().list_pending_approvals()
    return items


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalResponse)
async def approve(approval_id: UUID, db=Depends(get_db), container=Depends(get_app_container)):
    item = await ServiceFactory(db, container).security().approve(approval_id)
    if not item:
        raise HTTPException(status_code=404, detail="Approval not found")
    return item


@router.post("/approvals/{approval_id}/deny", response_model=ApprovalResponse)
async def deny(approval_id: UUID, db=Depends(get_db), container=Depends(get_app_container)):
    item = await ServiceFactory(db, container).security().deny(approval_id)
    if not item:
        raise HTTPException(status_code=404, detail="Approval not found")
    return item


@router.get("/audit", response_model=list[AuditLogResponse])
async def audit_log(
    limit: int = 50,
    offset: int = 0,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    return await ServiceFactory(db, container).security().list_audit_logs(limit, offset)


@router.get("/secrets", response_model=list[SecretMetaResponse])
async def list_secrets(db=Depends(get_db), container=Depends(get_app_container)):
    vault = ServiceFactory(db, container).security().secrets_vault()
    rows = await vault.list_names()
    return [SecretMetaResponse(name=r.name, description=r.description, created_at=r.created_at) for r in rows]


@router.post("/secrets", response_model=SecretMetaResponse)
async def store_secret(body: SecretCreate, db=Depends(get_db), container=Depends(get_app_container)):
    vault = ServiceFactory(db, container).security().secrets_vault()
    row = await vault.store(body.name, body.value, body.description)
    return SecretMetaResponse(name=row.name, description=row.description, created_at=row.created_at)


@router.post("/sandbox/run", response_model=SandboxRunResponse)
async def sandbox_run(
    body: SandboxRunRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    try:
        return await ServiceFactory(db, container).security().run_sandbox(
            body.language, body.code, body.timeout_seconds
        )
    except PermissionError as exc:
        raise HTTPException(status_code=202, detail=str(exc)) from exc
