from uuid import UUID

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.raspberry_pi.service import RaspberryPiService
from app.services.security.service import SecurityService
from app.services.security.types import ActionRisk, ActionType


class RaspberryPiAgent(BaseAgent):
    name = "raspberry_pi"

    def __init__(self, pi: RaspberryPiService, security: SecurityService) -> None:
        self._pi = pi
        self._security = security

    async def execute(self, context: AgentContext) -> AgentResult:
        host_id = context.metadata.get("host_id")
        if host_id:
            host_uuid = UUID(str(host_id))
        else:
            hosts = await self._pi.list_hosts()
            if not hosts:
                return AgentResult(
                    success=False,
                    output="No Raspberry Pi hosts configured. Add one via the dashboard or API.",
                )
            host_uuid = hosts[0].id

        msg = context.message.lower()
        if "sensor" in msg or "gpio" in msg or "i2c" in msg:
            sensor_type = "gpio" if "gpio" in msg else "i2c"
            result = await self._pi.read_sensor(host_uuid, sensor_type, "default")
            return AgentResult(success=True, output=str(result), data=result)

        if "service" in msg or "systemctl" in msg:
            services = await self._pi.list_services(host_uuid)
            return AgentResult(
                success=True,
                output=f"Found {len(services)} services",
                data={"services": services},
            )

        if "deploy" in msg:
            return AgentResult(
                success=True,
                output="Use POST /api/v1/pi/hosts/{id}/deploy with local_path and remote_path.",
            )

        command = self._extract_remote_command(context.message)
        if command:
            allowed = await self._security.check_action(
                ActionType.SSH_EXEC,
                ActionRisk.HIGH,
                f"SSH on Pi: {command}",
                {"host_id": str(host_uuid), "command": command},
                task_id=context.task_id,
            )
            if not allowed.approved:
                return AgentResult(
                    success=False,
                    output=allowed.message,
                    requires_approval=allowed.requires_approval,
                    approval_id=allowed.approval_id,
                )
            out = await self._pi.execute_remote(host_uuid, command)
            return AgentResult(success=True, output=out.stdout, data=out.model_dump())

        return AgentResult(
            success=True,
            output="Raspberry Pi agent ready. Commands: SSH exec, deploy, services, sensors.",
        )

    def can_handle(self, message: str) -> float:
        keywords = ["pi", "raspberry", "ssh", "deploy", "gpio", "sensor", "i2c"]
        hits = sum(1 for k in keywords if k in message.lower())
        return min(1.0, hits * 0.35)

    def _extract_remote_command(self, message: str) -> str | None:
        import re

        m = re.search(r"(?:run|execute|ssh)\s+(.+)$", message, re.I)
        return m.group(1).strip() if m else None
