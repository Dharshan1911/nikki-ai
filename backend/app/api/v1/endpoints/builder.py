from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_app_container, get_db
from app.schemas.builder import (
    BuilderAnalyzeRequest,
    BuilderAnalyzeResponse,
    BuilderDocsRequest,
    BuilderGenerateRequest,
    BuilderGenerateResponse,
)
from app.services.factory import ServiceFactory
from app.services.security.types import ActionRisk, ActionType

router = APIRouter()


@router.post("/analyze", response_model=BuilderAnalyzeResponse)
async def analyze(body: BuilderAnalyzeRequest, db=Depends(get_db), container=Depends(get_app_container)):
    plan = await ServiceFactory(db, container).builder().analyze_request(body.request)
    return BuilderAnalyzeResponse(plan=plan)


@router.post("/generate", response_model=BuilderGenerateResponse)
async def generate(body: BuilderGenerateRequest, db=Depends(get_db), container=Depends(get_app_container)):
    factory = ServiceFactory(db, container)
    check = await factory.security().check_action(
        ActionType.FILE_WRITE,
        ActionRisk.HIGH,
        f"Generate project: {body.plan.name}",
        {"plan": body.plan.model_dump()},
    )
    if not check.approved:
        raise HTTPException(status_code=202, detail={"approval_id": str(check.approval_id)})
    return await factory.builder().generate_project(body.plan)


@router.post("/install-deps")
async def install_deps(project_path: str, db=Depends(get_db), container=Depends(get_app_container)):
    output = await ServiceFactory(db, container).builder().install_dependencies(project_path)
    return {"output": output}


@router.post("/docs")
async def generate_docs(body: BuilderDocsRequest, db=Depends(get_db), container=Depends(get_app_container)):
    path = await ServiceFactory(db, container).builder().generate_documentation(body.project_path)
    return {"docs_path": path}
