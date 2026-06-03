from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ActionRequest(BaseModel):
    action_type: str
    risk_level: str = Field(..., pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    summary: str
    payload: dict[str, Any] = Field(default_factory=dict)
    task_id: UUID | None = None


class ApprovalResponse(BaseModel):
    id: UUID
    task_id: UUID | None
    action_type: str
    risk_level: str
    summary: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    id: UUID
    actor: str
    action_type: str
    resource: str | None
    outcome: str
    details: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SecretCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    value: str
    description: str | None = None


class SecretMetaResponse(BaseModel):
    name: str
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SandboxRunRequest(BaseModel):
    language: str = "python"
    code: str
    timeout_seconds: int = Field(default=30, ge=1, le=300)


class SandboxRunResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int
