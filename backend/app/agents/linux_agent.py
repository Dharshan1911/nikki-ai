from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.linux.service import LinuxService
from app.services.security.service import SecurityService
from app.services.security.types import ActionRisk, ActionType


class LinuxAgent(BaseAgent):
    name = "linux"

    def __init__(self, linux: LinuxService, security: SecurityService) -> None:
        self._linux = linux
        self._security = security

    async def execute(self, context: AgentContext) -> AgentResult:
        msg = context.message.lower()

        if any(w in msg for w in ["cpu", "memory", "disk", "metrics", "system"]):
            metrics = self._linux.get_system_metrics()
            output = (
                f"CPU: {metrics.cpu_percent}% | "
                f"Memory: {metrics.memory_percent}% | "
                f"Disk: {metrics.disk_percent}% | "
                f"Load: {metrics.load_average}"
            )
            return AgentResult(success=True, output=output, data=metrics.model_dump())

        if "launch" in msg or "open app" in msg:
            app = self._extract_app_name(context.message)
            allowed = await self._security.check_action(
                ActionType.APP_LAUNCH,
                ActionRisk.MEDIUM,
                f"Launch application: {app}",
                {"application": app},
                task_id=context.task_id,
            )
            if not allowed.approved:
                return AgentResult(
                    success=False,
                    output=allowed.message,
                    requires_approval=allowed.requires_approval,
                    approval_id=allowed.approval_id,
                )
            result = await self._linux.launch_application(app)
            return AgentResult(success=True, output=result, data={"application": app})

        if "list" in msg and ("file" in msg or "directory" in msg or "folder" in msg):
            path = self._extract_path(context.message) or "."
            listing = self._linux.list_directory(path)
            return AgentResult(
                success=True,
                output=f"Listed {len(listing.entries)} entries in {path}",
                data=listing.model_dump(),
            )

        command = self._extract_command(context.message)
        if command:
            allowed = await self._security.check_action(
                ActionType.TERMINAL_EXEC,
                self._linux.assess_command_risk(command),
                f"Execute: {command}",
                {"command": command},
                task_id=context.task_id,
            )
            if not allowed.approved:
                return AgentResult(
                    success=False,
                    output=allowed.message,
                    requires_approval=allowed.requires_approval,
                    approval_id=allowed.approval_id,
                )
            exec_result = await self._linux.execute_command(command)
            output = exec_result.stdout or exec_result.stderr or "(no output)"
            return AgentResult(success=exec_result.exit_code == 0, output=output, data=exec_result.model_dump())

        return AgentResult(
            success=True,
            output="Linux agent ready. Ask about files, terminal commands, apps, or system metrics.",
        )

    def can_handle(self, message: str) -> float:
        keywords = ["file", "folder", "terminal", "command", "launch", "cpu", "memory", "disk", "ls "]
        hits = sum(1 for k in keywords if k in message.lower())
        return min(1.0, hits * 0.3)

    def _extract_path(self, message: str) -> str | None:
        import re

        m = re.search(r"(?:in|at|path)\s+([/~.\w-]+)", message, re.I)
        return m.group(1) if m else None

    def _extract_app_name(self, message: str) -> str:
        import re

        m = re.search(r"launch\s+(\S+)", message, re.I)
        return m.group(1) if m else "xdg-open"

    def _extract_command(self, message: str) -> str | None:
        import re

        m = re.search(r"(?:run|execute|exec)\s+(.+)$", message, re.I)
        return m.group(1).strip() if m else None
