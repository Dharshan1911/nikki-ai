from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_app_container, get_db
from app.schemas.pi import (
    PiDeployRequest,
    PiExecRequest,
    PiHostCreate,
    PiHostFingerprintResponse,
    PiHostResponse,
    PiHostTrustRequest,
    PiSensorReadRequest,
)
from app.services.factory import ServiceFactory
from app.services.raspberry_pi.host_keys import SSHHostKeyError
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


@router.get("/hosts/{host_id}/fingerprint", response_model=PiHostFingerprintResponse)
async def get_host_fingerprint(
    host_id: UUID, db=Depends(get_db), container=Depends(get_app_container)
):
    pi = ServiceFactory(db, container).pi()
    host = await pi.get_host(host_id)
    try:
        fingerprint = await pi.probe_host_fingerprint(host_id)
    except (SSHHostKeyError, OSError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return PiHostFingerprintResponse(
        host_id=host_id,
        fingerprint=fingerprint,
        trusted=host.host_key_fingerprint is not None,
    )


@router.post("/hosts/{host_id}/trust", response_model=PiHostResponse)
async def trust_host(
    host_id: UUID,
    body: PiHostTrustRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    pi = ServiceFactory(db, container).pi()
    try:
        return await pi.trust_host(host_id, body.fingerprint)
    except SSHHostKeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
    try:
        return await factory.pi().execute_remote(host_id, body.command, body.timeout_seconds)
    except SSHHostKeyError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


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
    try:
        msg = await factory.pi().deploy_file(host_id, body.local_path, body.remote_path)
    except SSHHostKeyError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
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
