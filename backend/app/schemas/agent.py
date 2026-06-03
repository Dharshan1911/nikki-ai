from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AgentRunRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: UUID | None = None
    preferred_agent: str | None = None


class AgentRunResponse(BaseModel):
    task_id: UUID
    status: str
    agent_name: str
    message: str | None = None
    approval_id: UUID | None = None


class AgentTaskResponse(BaseModel):
    id: UUID
    conversation_id: UUID | None
    agent_name: str
    status: str
    input_message: str
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}
