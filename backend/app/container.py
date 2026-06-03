from functools import lru_cache

from app.agents.github_research_agent import GitHubResearchAgent
from app.agents.linux_agent import LinuxAgent
from app.agents.message_bus import InMemoryMessageBus, MessageBus, RedisMessageBus
from app.agents.orchestrator import AgentOrchestrator
from app.agents.project_builder_agent import ProjectBuilderAgent
from app.agents.raspberry_pi_agent import RaspberryPiAgent
from app.agents.registry import AgentRegistry
from app.agents.voice_agent import VoiceAgent
from app.core.config import settings
from app.services.conversation.memory import ConversationMemoryService
from app.services.llm.provider import create_llm_provider


class Container:
    """Application-wide dependency container (wired per-request for DB-bound services)."""

    def __init__(self) -> None:
        self.llm = create_llm_provider()
        self.memory_service = ConversationMemoryService()
        self.message_bus: MessageBus = self._create_message_bus()
        self.registry = AgentRegistry()

    def _create_message_bus(self) -> MessageBus:
        if settings.use_redis_bus:
            try:
                return RedisMessageBus(settings.redis_url)
            except Exception:
                pass
        return InMemoryMessageBus()

    def build_orchestrator(
        self,
        db,
        security,
        voice,
        linux,
        pi,
        github,
        builder,
    ) -> AgentOrchestrator:
        self.registry.register(VoiceAgent(voice))
        self.registry.register(LinuxAgent(linux, security))
        self.registry.register(RaspberryPiAgent(pi, security))
        self.registry.register(GitHubResearchAgent(github))
        self.registry.register(ProjectBuilderAgent(builder, security))
        orch = AgentOrchestrator(self.registry, self.message_bus, self.memory_service)
        self.registry.register(orch)
        return orch


@lru_cache
def get_container() -> Container:
    return Container()
