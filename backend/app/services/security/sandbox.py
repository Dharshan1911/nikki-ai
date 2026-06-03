import logging
import tempfile
from pathlib import Path

from app.core.config import settings
from app.schemas.security import SandboxRunResponse

logger = logging.getLogger(__name__)


class SandboxExecutor:
    async def run(self, language: str, code: str, timeout: int = 30) -> SandboxRunResponse:
        if not settings.sandbox_enabled:
            return SandboxRunResponse(
                stdout="Sandbox disabled",
                stderr="",
                exit_code=1,
            )
        ext = {"python": ".py", "javascript": ".js", "bash": ".sh"}.get(language, ".txt")
        cmd = {
            "python": ["python", "/workspace/script.py"],
            "javascript": ["node", "/workspace/script.js"],
            "bash": ["bash", "/workspace/script.sh"],
        }.get(language, ["cat", "/workspace/script.txt"])

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / f"script{ext}"
            script.write_text(code)
            try:
                import docker

                client = docker.from_env()
                container = client.containers.run(
                    settings.sandbox_image,
                    command=cmd,
                    volumes={str(tmp): {"bind": "/workspace", "mode": "ro"}},
                    network_disabled=True,
                    mem_limit="256m",
                    cpu_quota=50000,
                    remove=True,
                    detach=False,
                    timeout=timeout,
                )
                stdout = container.decode() if isinstance(container, bytes) else str(container)
                return SandboxRunResponse(stdout=stdout, stderr="", exit_code=0)
            except Exception as exc:
                logger.warning("Sandbox execution failed: %s", exc)
                return SandboxRunResponse(stdout="", stderr=str(exc), exit_code=1)
