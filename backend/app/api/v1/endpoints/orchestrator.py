from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_app_container, get_db
from app.db.models.agent_task import AgentTask
from app.schemas.agent import AgentRunRequest, AgentRunResponse, AgentTaskResponse
from app.schemas.common import PaginatedResponse
from app.services.factory import ServiceFactory

router = APIRouter()


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    body: AgentRunRequest,
    db: AsyncSession = Depends(get_db),
    container=Depends(get_app_container),
):
    factory = ServiceFactory(db, container)
    orchestrator = factory.orchestrator()
    try:
        task, result = await orchestrator.run(
            db,
            body.message,
            body.conversation_id,
            body.preferred_agent,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    status_code = status.HTTP_202_ACCEPTED if result.requires_approval else status.HTTP_200_OK
    return AgentRunResponse(
        task_id=task.id,
        status=task.status,
        agent_name=task.agent_name,
        message=result.output,
        approval_id=result.approval_id,
    )


@router.get("/tasks/{task_id}", response_model=AgentTaskResponse)
async def get_task(task_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AgentTask).where(AgentTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks", response_model=PaginatedResponse[AgentTaskResponse])
async def list_tasks(
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(AgentTask).order_by(AgentTask.created_at.desc()).offset(offset).limit(page_size)
    )
    items = list(result.scalars().all())
    return PaginatedResponse(items=items, total=len(items), page=page, page_size=page_size)
