import asyncio
import logging
import os
import shlex
from pathlib import Path

import psutil

from app.core.config import settings
from app.schemas.linux import FileListResponse, SystemMetricsResponse, TerminalExecResponse
from app.services.security.types import ActionRisk

logger = logging.getLogger(__name__)


class LinuxService:
    def list_directory(self, path: str) -> FileListResponse:
        resolved = Path(path).expanduser().resolve()
        entries = []
        for entry in resolved.iterdir():
            entries.append(
                {
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": entry.stat().st_size if entry.is_file() else None,
                }
            )
        return FileListResponse(path=str(resolved), entries=entries)

    def read_file(self, path: str, max_bytes: int = 1_000_000) -> str:
        resolved = Path(path).expanduser().resolve()
        return resolved.read_text(encoding="utf-8", errors="replace")[:max_bytes]

    def write_file(self, path: str, content: str) -> None:
        resolved = Path(path).expanduser().resolve()
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding="utf-8")

    async def launch_application(self, application: str, args: list[str] | None = None) -> str:
        cmd = [application] + (args or [])
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            start_new_session=True,
        )
        return f"Launched {application} (pid {proc.pid})"

    def assess_command_risk(self, command: str) -> ActionRisk:
        lower = command.lower()
        for pattern in settings.blocked_patterns_list:
            if pattern.lower() in lower:
                return ActionRisk.CRITICAL
        if any(d in lower for d in ["sudo", "rm ", "chmod 777", "mkfs", "dd "]):
            return ActionRisk.HIGH
        first = shlex.split(command)[0] if command.strip() else ""
        if first and first not in settings.allowed_prefixes_list:
            return ActionRisk.MEDIUM
        return ActionRisk.LOW

    async def execute_command(
        self, command: str, cwd: str | None = None, timeout: int = 60
    ) -> TerminalExecResponse:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd or os.getcwd(),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            return TerminalExecResponse(stdout="", stderr="Command timed out", exit_code=-1)
        return TerminalExecResponse(
            stdout=stdout_b.decode(errors="replace"),
            stderr=stderr_b.decode(errors="replace"),
            exit_code=proc.returncode or 0,
        )

    def get_system_metrics(self) -> SystemMetricsResponse:
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        return SystemMetricsResponse(
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=mem.percent,
            memory_available_mb=mem.available / (1024 * 1024),
            disk_percent=disk.percent,
            load_average=list(os.getloadavg()),
        )
