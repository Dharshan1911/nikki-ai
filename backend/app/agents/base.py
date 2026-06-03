from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass
class AgentContext:
    task_id: UUID
    conversation_id: UUID | None
    message: str
    memory: list[dict[str, str]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    success: bool
    output: str
    data: dict[str, Any] = field(default_factory=dict)
    requires_approval: bool = False
    approval_id: UUID | None = None


class BaseAgent(ABC):
    name: str = "base"

    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResult:
        """Run agent logic for the given task context."""

    def can_handle(self, message: str) -> float:
        """Return confidence 0-1 that this agent should handle the message."""
        return 0.0
