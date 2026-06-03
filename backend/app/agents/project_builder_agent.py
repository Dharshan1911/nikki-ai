from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.project_builder.service import ProjectBuilderService
from app.services.security.service import SecurityService
from app.services.security.types import ActionRisk, ActionType


class ProjectBuilderAgent(BaseAgent):
    name = "project_builder"

    def __init__(
        self,
        builder: ProjectBuilderService,
        security: SecurityService,
    ) -> None:
        self._builder = builder
        self._security = security

    async def execute(self, context: AgentContext) -> AgentResult:
        plan = await self._builder.analyze_request(context.message)

        allowed = await self._security.check_action(
            ActionType.FILE_WRITE,
            ActionRisk.HIGH,
            f"Generate project: {plan.name}",
            {"plan": plan.model_dump()},
            task_id=context.task_id,
        )
        if not allowed.approved:
            return AgentResult(
                success=False,
                output=allowed.message,
                requires_approval=allowed.requires_approval,
                approval_id=allowed.approval_id,
            )

        generated = await self._builder.generate_project(plan)
        docs = await self._builder.generate_documentation(generated.project_path)

        return AgentResult(
            success=True,
            output=f"Created project '{plan.name}' at {generated.project_path} with {len(generated.files_created)} files.",
            data={
                "plan": plan.model_dump(),
                "project_path": generated.project_path,
                "files": generated.files_created,
                "docs": docs,
            },
        )

    def can_handle(self, message: str) -> float:
        keywords = ["build", "create", "scaffold", "generate", "project", "architecture", "app"]
        hits = sum(1 for k in keywords if k in message.lower())
        return min(1.0, hits * 0.35)
