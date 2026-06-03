import asyncio
import logging

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app import __version__
from app.config import Settings, get_settings
from app.executor import DockerSandboxExecutor
from app.schemas import SandboxRunRequest, SandboxRunResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

api_key_header = APIKeyHeader(name="X-Sandbox-API-Key", auto_error=False)

app = FastAPI(
    title="Nexus Sandbox Service",
    description="Isolated code execution — only this service may access Docker",
    version=__version__,
    docs_url=None,
    redoc_url=None,
)


def verify_api_key(
    api_key: str | None = Security(api_key_header),
    settings: Settings = Depends(get_settings),
) -> None:
    if api_key != settings.sandbox_service_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing sandbox API key",
        )


def get_executor(settings: Settings = Depends(get_settings)) -> DockerSandboxExecutor:
    return DockerSandboxExecutor(settings)


@app.get("/health")
async def health():
    return {"status": "ok", "version": __version__}


@app.post(
    "/api/v1/run",
    response_model=SandboxRunResponse,
    dependencies=[Depends(verify_api_key)],
)
async def run_code(
    body: SandboxRunRequest,
    executor: DockerSandboxExecutor = Depends(get_executor),
    settings: Settings = Depends(get_settings),
):
    timeout = min(body.timeout_seconds, settings.max_timeout_seconds)
    return await asyncio.to_thread(
        executor.run,
        body.language,
        body.code,
        timeout,
    )
