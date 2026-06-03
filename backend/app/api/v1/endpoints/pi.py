from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_app_container, get_db
from app.schemas.pi import PiDeployRequest, PiExecRequest, PiHostCreate, PiHostResponse, PiSensorReadRequest
from app.services.factory import ServiceFactory
from app.services.security.types import ActionRisk, ActionType

router = APIRouter()


@router.get("/hosts", response_model=list[PiHostResponse])
async def list_hosts(db=Depends(get_db), container=Depends(get_app_container)):
    hosts = await ServiceFactory(db, container).pi().list_hosts()
    return hosts


@router.post("/hosts", response_model=PiHostResponse)
async def add_host(body: PiHostCreate, db=Depends(get_db), container=Depends(get_app_container)):
    host = await ServiceFactory(db, container).pi().add_host(body)
    return host


@router.post("/hosts/{host_id}/exec")
async def exec_remote(
    host_id: UUID,
    body: PiExecRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    factory = ServiceFactory(db, container)
    check = await factory.security().check_action(
        ActionType.SSH_EXEC,
        ActionRisk.HIGH,
        f"SSH exec on {host_id}: {body.command}",
        {"host_id": str(host_id), "command": body.command},
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    return await factory.pi().execute_remote(host_id, body.command, body.timeout_seconds)


@router.post("/hosts/{host_id}/deploy")
async def deploy(
    host_id: UUID,
    body: PiDeployRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    factory = ServiceFactory(db, container)
    check = await factory.security().check_action(
        ActionType.FILE_WRITE,
        ActionRisk.HIGH,
        f"Deploy to {host_id}",
        body.model_dump(),
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    msg = await factory.pi().deploy_file(host_id, body.local_path, body.remote_path)
    return {"status": msg}


@router.get("/hosts/{host_id}/services")
async def services(host_id: UUID, db=Depends(get_db), container=Depends(get_app_container)):
    return await ServiceFactory(db, container).pi().list_services(host_id)


@router.post("/hosts/{host_id}/sensors/read")
async def read_sensor(
    host_id: UUID,
    body: PiSensorReadRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    return await ServiceFactory(db, container).pi().read_sensor(
        host_id, body.sensor_type, body.pin_or_address
    )
