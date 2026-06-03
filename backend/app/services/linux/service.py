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

# Shell metacharacters that must not appear in command strings (no shell invocation).
_FORBIDDEN_SHELL_CHARS = frozenset(";|&><`$()")


class WorkspaceAccessError(ValueError):
    """Raised when a path is outside the workspace jail or escapes via symlinks."""


class LinuxService:
    def __init__(self) -> None:
        self._workspace_root = self._init_workspace_root()

    def _init_workspace_root(self) -> Path:
        root = Path(settings.linux_workspace_dir)
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    def _is_inside_workspace(self, root: Path, path: Path) -> bool:
        root_resolved = root.resolve()
        try:
            path.resolve().relative_to(root_resolved)
            return True
        except ValueError:
            return False

    def _resolve_workspace_path(self, path: str, *, must_exist: bool = False) -> Path:
        """
        Resolve a user path strictly inside the workspace root.
        Does not use expanduser(). Rejects traversal and symlink escapes.
        """
        root = self._workspace_root
        user = (path or ".").strip() or "."
        user_path = Path(user)

        if user_path.is_absolute():
            if not user_path.is_relative_to(root):
                raise WorkspaceAccessError("Path is outside the workspace")
            walk_parts = user_path.relative_to(root).parts
        else:
            walk_parts = user_path.parts

        current = root
        for part in walk_parts:
            if part == "..":
                if current == root:
                    raise WorkspaceAccessError("Path escapes workspace")
                current = current.parent
            elif part != ".":
                next_path = current / part
                if next_path.is_symlink():
                    link_target = next_path.resolve()
                    if not self._is_inside_workspace(root, link_target):
                        raise WorkspaceAccessError("Symlink escapes workspace")
                    current = link_target
                else:
                    current = next_path

        if current.exists():
            resolved = current.resolve()
            if not self._is_inside_workspace(root, resolved):
                raise WorkspaceAccessError("Symlink escapes workspace")
            current = resolved
        else:
            ancestor = current.parent
            while ancestor != root and ancestor != ancestor.parent:
                if ancestor.exists() and ancestor.is_symlink():
                    link_target = ancestor.resolve()
                    if not self._is_inside_workspace(root, link_target):
                        raise WorkspaceAccessError("Symlink escapes workspace")
                ancestor = ancestor.parent

        if must_exist and not current.exists():
            raise WorkspaceAccessError(f"Path does not exist: {path}")

        return current

    def _resolve_workspace_cwd(self, cwd: str | None) -> Path:
        if cwd is None or not str(cwd).strip():
            return self._workspace_root
        return self._resolve_workspace_path(cwd, must_exist=True)

    def list_directory(self, path: str) -> FileListResponse:
        resolved = self._resolve_workspace_path(path, must_exist=True)
        if not resolved.is_dir():
            raise WorkspaceAccessError(f"Not a directory: {path}")
        root = self._workspace_root
        entries = []
        for entry in resolved.iterdir():
            entry_resolved = entry.resolve()
            if not self._is_inside_workspace(root, entry_resolved):
                logger.warning("Skipping directory entry outside workspace: %s", entry)
                continue
            entries.append(
                {
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": entry.stat().st_size if entry.is_file() else None,
                }
            )
        return FileListResponse(path=str(resolved), entries=entries)

    def read_file(self, path: str, max_bytes: int = 1_000_000) -> str:
        resolved = self._resolve_workspace_path(path, must_exist=True)
        if not resolved.is_file():
            raise WorkspaceAccessError(f"Not a file: {path}")
        return resolved.read_text(encoding="utf-8", errors="replace")[:max_bytes]

    def write_file(self, path: str, content: str) -> None:
        resolved = self._resolve_workspace_path(path, must_exist=False)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        parent_resolved = resolved.parent.resolve()
        if not self._is_inside_workspace(self._workspace_root, parent_resolved):
            raise WorkspaceAccessError("Parent path is outside the workspace")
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

    def _validate_command_string(self, command: str) -> str | None:
        if not command or not command.strip():
            return "Command must not be empty"
        for char in command:
            if char in _FORBIDDEN_SHELL_CHARS:
                return f"Shell metacharacter {char!r} is not allowed"
        return None

    def _parse_command_argv(self, command: str) -> tuple[list[str] | None, str | None]:
        """Return (argv, error_message). error_message is set when parsing/validation fails."""
        validation_error = self._validate_command_string(command)
        if validation_error:
            return None, validation_error
        try:
            argv = shlex.split(command, posix=True)
        except ValueError as exc:
            return None, f"Invalid command syntax: {exc}"
        if not argv:
            return None, "Command must not be empty"
        return argv, None

    def assess_command_risk(self, command: str) -> ActionRisk:
        argv, parse_error = self._parse_command_argv(command)
        if parse_error:
            return ActionRisk.CRITICAL
        lower = command.lower()
        for pattern in settings.blocked_patterns_list:
            if pattern.lower() in lower:
                return ActionRisk.CRITICAL
        if any(d in lower for d in ["sudo", "rm ", "chmod 777", "mkfs", "dd "]):
            return ActionRisk.HIGH
        first = argv[0]
        if first not in settings.allowed_prefixes_list:
            return ActionRisk.MEDIUM
        return ActionRisk.LOW

    async def execute_command(
        self, command: str, cwd: str | None = None, timeout: int = 60
    ) -> TerminalExecResponse:
        argv, validation_error = self._parse_command_argv(command)
        if validation_error:
            return TerminalExecResponse(stdout="", stderr=validation_error, exit_code=1)

        try:
            work_dir = self._resolve_workspace_cwd(cwd)
        except WorkspaceAccessError as exc:
            return TerminalExecResponse(stdout="", stderr=str(exc), exit_code=1)

        proc = await asyncio.create_subprocess_exec(
            *argv,
            cwd=str(work_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return TerminalExecResponse(stdout="", stderr="Command timed out", exit_code=-1)
        return TerminalExecResponse(
            stdout=stdout_b.decode(errors="replace"),
            stderr=stderr_b.decode(errors="replace"),
            exit_code=proc.returncode if proc.returncode is not None else 0,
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
