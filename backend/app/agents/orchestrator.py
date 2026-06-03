import logging
import re
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.message_bus import AgentMessage, MessageBus, MessageType, channel_for_task
from app.agents.registry import AgentRegistry
from app.db.models.agent_task import AgentTask
from app.db.models.conversation import Conversation, Message
from app.services.conversation.memory import ConversationMemoryService

logger = logging.getLogger(__name__)

INTENT_PATTERNS: dict[str, list[str]] = {
    "voice": [r"\b(speak|say|voice|listen|wake)\b"],
    "linux": [r"\b(file|folder|terminal|command|launch|cpu|memory|disk)\b"],
    "raspberry_pi": [r"\b(pi|raspberry|ssh|deploy|gpio|sensor|i2c)\b"],
    "github_research": [r"\b(github|repository|repo|compare|stars)\b"],
    "project_builder": [r"\b(build|create|scaffold|generate|project|architecture)\b"],
}


class AgentOrchestrator(BaseAgent):
    name = "orchestrator"

    def __init__(
        self,
        registry: AgentRegistry,
        message_bus: MessageBus,
        memory_service: ConversationMemoryService,
    ) -> None:
        self._registry = registry
        self._bus = message_bus
        self._memory = memory_service

    def classify_intent(self, message: str) -> str:
        lower = message.lower()
        best_agent = "orchestrator"
        best_score = 0.0
        for agent_name, patterns in INTENT_PATTERNS.items():
            score = sum(1 for p in patterns if re.search(p, lower))
            if score > best_score:
                best_score = score
                best_agent = agent_name
        return best_agent

    async def run(
        self,
        db: AsyncSession,
        message: str,
        conversation_id: UUID | None = None,
        preferred_agent: str | None = None,
    ) -> tuple[AgentTask, AgentResult]:
        if conversation_id is None:
            conv = Conversation(title=message[:80], channel="text")
            db.add(conv)
            await db.flush()
            conversation_id = conv.id

        await self._memory.append_user_message(db, conversation_id, message)

        intent = preferred_agent or self.classify_intent(message)
        agent = self._registry.get(intent) or self._registry.resolve(message, preferred_agent)
        if agent is None:
            raise RuntimeError("No agent available")

        memory = await self._memory.get_recent_messages(db, conversation_id, limit=20)

        task = AgentTask(
            id=uuid4(),
            conversation_id=conversation_id,
            agent_name=agent.name,
            status="running",
            input_message=message,
        )
        db.add(task)
        await db.flush()

        ctx = AgentContext(
            task_id=task.id,
            conversation_id=conversation_id,
            message=message,
            memory=memory,
        )

        await self._bus.publish(
            channel_for_task(str(task.id)),
            AgentMessage(
                source="orchestrator",
                task_id=str(task.id),
                type=MessageType.EVENT,
                payload={"status": "started", "agent": agent.name},
            ),
        )

        try:
            result = await agent.execute(ctx)
            task.status = "awaiting_approval" if result.requires_approval else "completed"
            task.result = {"output": result.output, "data": result.data}
            if not result.requires_approval:
                task.completed_at = datetime.now(timezone.utc)
                await self._memory.append_assistant_message(
                    db, conversation_id, result.output, agent.name
                )
            await db.flush()
            return task, result
        except Exception as exc:
            logger.exception("Agent execution failed")
            task.status = "failed"
            task.error = str(exc)
            await db.flush()
            raise

    async def execute(self, context: AgentContext) -> AgentResult:
        return AgentResult(
            success=True,
            output="Orchestrator delegates via run(); use orchestrator.run() directly.",
        )

    def can_handle(self, message: str) -> float:
        return 0.1
