import logging
import tempfile
from pathlib import Path

import docker

from app.config import Settings
from app.schemas import SandboxRunResponse

logger = logging.getLogger(__name__)

_LANGUAGE_CONFIG = {
    "python": (".py", ["python", "/workspace/script.py"]),
    "javascript": (".js", ["node", "/workspace/script.js"]),
    "bash": (".sh", ["bash", "/workspace/script.sh"]),
}


class DockerSandboxExecutor:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def run(self, language: str, code: str, timeout: int) -> SandboxRunResponse:
        if not self._settings.sandbox_enabled:
            return SandboxRunResponse(
                stdout="",
                stderr="Sandbox disabled",
                exit_code=1,
            )

        if len(code.encode("utf-8")) > self._settings.max_code_bytes:
            return SandboxRunResponse(
                stdout="",
                stderr=f"Code exceeds maximum size of {self._settings.max_code_bytes} bytes",
                exit_code=1,
            )

        ext, cmd = _LANGUAGE_CONFIG.get(
            language, (".txt", ["cat", "/workspace/script.txt"])
        )

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / f"script{ext}"
            script.write_text(code, encoding="utf-8")
            try:
                client = docker.from_env()
                output = client.containers.run(
                    self._settings.sandbox_image,
                    command=cmd,
                    volumes={str(tmp): {"bind": "/workspace", "mode": "ro"}},
                    network_disabled=True,
                    mem_limit=self._settings.mem_limit,
                    cpu_quota=self._settings.cpu_quota,
                    remove=True,
                    detach=False,
                    timeout=timeout,
                )
                stdout = output.decode() if isinstance(output, bytes) else str(output)
                return SandboxRunResponse(stdout=stdout, stderr="", exit_code=0)
            except docker.errors.ContainerError as exc:
                stderr = exc.stderr.decode(errors="replace") if exc.stderr else str(exc)
                stdout = exc.stdout.decode(errors="replace") if exc.stdout else ""
                return SandboxRunResponse(
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=exc.exit_status or 1,
                )
            except Exception as exc:
                logger.warning("Sandbox container run failed: %s", exc)
                return SandboxRunResponse(stdout="", stderr=str(exc), exit_code=1)
