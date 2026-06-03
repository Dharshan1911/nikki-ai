import logging

import httpx

from app.core.config import settings
from app.schemas.security import SandboxRunResponse

logger = logging.getLogger(__name__)


class SandboxExecutor:
    """Delegates code execution to the isolated sandbox-service over HTTP."""

    async def run(self, language: str, code: str, timeout: int = 30) -> SandboxRunResponse:
        if not settings.sandbox_enabled:
            return SandboxRunResponse(
                stdout="",
                stderr="Sandbox disabled",
                exit_code=1,
            )

        if not settings.sandbox_service_url:
            return SandboxRunResponse(
                stdout="",
                stderr="Sandbox service URL is not configured",
                exit_code=1,
            )

        url = f"{settings.sandbox_service_url.rstrip('/')}/api/v1/run"
        headers = {"X-Sandbox-API-Key": settings.sandbox_service_api_key or ""}

        try:
            async with httpx.AsyncClient(timeout=float(timeout) + 10.0) as client:
                response = await client.post(
                    url,
                    json={
                        "language": language,
                        "code": code,
                        "timeout_seconds": timeout,
                    },
                    headers=headers,
                )
            if response.status_code == 401:
                return SandboxRunResponse(
                    stdout="",
                    stderr="Sandbox service authentication failed",
                    exit_code=1,
                )
            if response.status_code >= 400:
                detail = response.text[:500]
                return SandboxRunResponse(
                    stdout="",
                    stderr=f"Sandbox service error ({response.status_code}): {detail}",
                    exit_code=1,
                )
            data = response.json()
            return SandboxRunResponse(
                stdout=data.get("stdout", ""),
                stderr=data.get("stderr", ""),
                exit_code=data.get("exit_code", 1),
            )
        except httpx.TimeoutException:
            return SandboxRunResponse(
                stdout="",
                stderr="Sandbox service request timed out",
                exit_code=-1,
            )
        except httpx.RequestError as exc:
            logger.warning("Sandbox service unreachable: %s", exc)
            return SandboxRunResponse(
                stdout="",
                stderr=f"Sandbox service unreachable: {exc}",
                exit_code=1,
            )
