import logging
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.approval import ApprovalRequest
from app.db.models.audit import AuditLog
from app.services.security.sandbox import SandboxExecutor
from app.services.security.secrets import SecretsVault
from app.services.security.types import ActionRisk, ActionType, CheckResult

logger = logging.getLogger(__name__)


class SecurityService:
    def __init__(
        self,
        db: AsyncSession,
        secrets: SecretsVault,
        sandbox: SandboxExecutor,
    ) -> None:
        self._db = db
        self._secrets = secrets
        self._sandbox = sandbox
        self._pending: dict[UUID, ApprovalRequest] = {}

    async def check_action(
        self,
        action_type: ActionType,
        risk: ActionRisk,
        summary: str,
        payload: dict,
        task_id: UUID | None = None,
    ) -> CheckResult:
        needs_approval = risk in (ActionRisk.HIGH, ActionRisk.CRITICAL) or (
            settings.require_approval_for_dangerous and risk == ActionRisk.HIGH
        )
        if risk == ActionRisk.CRITICAL:
            needs_approval = True
        if risk == ActionRisk.LOW:
            await self._audit(action_type.value, summary, "success", payload)
            return CheckResult(approved=True)

        if not needs_approval:
            await self._audit(action_type.value, summary, "success", payload)
            return CheckResult(approved=True)

        approval = ApprovalRequest(
            id=uuid4(),
            task_id=task_id,
            action_type=action_type.value,
            risk_level=risk.value,
            summary=summary,
            payload=payload,
            status="pending",
        )
        self._db.add(approval)
        await self._db.flush()
        await self._audit(action_type.value, summary, "pending", payload)
        return CheckResult(
            approved=False,
            requires_approval=True,
            approval_id=approval.id,
            message=f"Approval required: {summary}",
        )

    async def approve(self, approval_id: UUID) -> ApprovalRequest | None:
        result = await self._db.execute(
            select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
        )
        approval = result.scalar_one_or_none()
        if not approval:
            return None
        approval.status = "approved"
        from datetime import datetime, timezone

        approval.resolved_at = datetime.now(timezone.utc)
        await self._audit(approval.action_type, approval.summary, "approved", approval.payload)
        return approval

    async def deny(self, approval_id: UUID) -> ApprovalRequest | None:
        result = await self._db.execute(
            select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
        )
        approval = result.scalar_one_or_none()
        if not approval:
            return None
        approval.status = "denied"
        from datetime import datetime, timezone

        approval.resolved_at = datetime.now(timezone.utc)
        await self._audit(approval.action_type, approval.summary, "denied", approval.payload)
        return approval

    async def list_pending_approvals(self) -> list[ApprovalRequest]:
        result = await self._db.execute(
            select(ApprovalRequest).where(ApprovalRequest.status == "pending")
        )
        return list(result.scalars().all())

    async def list_audit_logs(self, limit: int = 50, offset: int = 0) -> list[AuditLog]:
        result = await self._db.execute(
            select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all())

    async def run_sandbox(self, language: str, code: str, timeout: int = 30):
        check = await self.check_action(
            ActionType.SANDBOX_RUN,
            ActionRisk.MEDIUM,
            f"Sandbox run ({language})",
            {"language": language},
        )
        if not check.approved:
            raise PermissionError(check.message)
        return await self._sandbox.run(language, code, timeout)

    def secrets_vault(self) -> SecretsVault:
        return self._secrets

    async def _audit(
        self, action_type: str, resource: str, outcome: str, details: dict
    ) -> None:
        log = AuditLog(
            actor="nexus",
            action_type=action_type,
            resource=resource[:512],
            outcome=outcome,
            details=details,
        )
        self._db.add(log)
