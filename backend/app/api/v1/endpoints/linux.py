from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_app_container, get_db
from app.schemas.linux import (
    AppLaunchRequest,
    FileListResponse,
    FileReadRequest,
    FileWriteRequest,
    SystemMetricsResponse,
    TerminalExecRequest,
    TerminalExecResponse,
)
from app.services.factory import ServiceFactory
from app.services.security.types import ActionRisk, ActionType

router = APIRouter()


@router.get("/files", response_model=FileListResponse)
async def list_files(path: str = ".", db=Depends(get_db), container=Depends(get_app_container)):
    return ServiceFactory(db, container).linux().list_directory(path)


@router.post("/files/read")
async def read_file(body: FileReadRequest, db=Depends(get_db), container=Depends(get_app_container)):
    return {"content": ServiceFactory(db, container).linux().read_file(body.path)}


@router.post("/files/write")
async def write_file(body: FileWriteRequest, db=Depends(get_db), container=Depends(get_app_container)):
    factory = ServiceFactory(db, container)
    check = await factory.security().check_action(
        ActionType.FILE_WRITE,
        ActionRisk.HIGH,
        f"Write file: {body.path}",
        {"path": body.path},
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    factory.linux().write_file(body.path, body.content)
    return {"status": "written", "path": body.path}


@router.post("/apps/launch")
async def launch_app(body: AppLaunchRequest, db=Depends(get_db), container=Depends(get_app_container)):
    factory = ServiceFactory(db, container)
    check = await factory.security().check_action(
        ActionType.APP_LAUNCH,
        ActionRisk.MEDIUM,
        f"Launch: {body.application}",
        body.model_dump(),
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    result = await factory.linux().launch_application(body.application, body.args)
    return {"status": result}


@router.post("/terminal/exec", response_model=TerminalExecResponse)
async def terminal_exec(
    body: TerminalExecRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    factory = ServiceFactory(db, container)
    linux = factory.linux()
    risk = linux.assess_command_risk(body.command)
    check = await factory.security().check_action(
        ActionType.TERMINAL_EXEC,
        risk,
        f"Execute: {body.command}",
        body.model_dump(),
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    return await linux.execute_command(body.command, body.cwd, body.timeout_seconds)


@router.get("/system/metrics", response_model=SystemMetricsResponse)
async def system_metrics(db=Depends(get_db), container=Depends(get_app_container)):
    return ServiceFactory(db, container).linux().get_system_metrics()
