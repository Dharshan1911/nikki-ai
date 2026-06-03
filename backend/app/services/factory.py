from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import AgentOrchestrator
from app.container import Container
from app.services.github.service import GitHubResearchService
from app.services.linux.service import LinuxService
from app.services.project_builder.service import ProjectBuilderService
from app.services.raspberry_pi.service import RaspberryPiService
from app.services.security.sandbox import SandboxExecutor
from app.services.security.secrets import SecretsVault
from app.services.security.service import SecurityService
from app.services.voice.service import VoiceService


class ServiceFactory:
    """Per-request factory for DB-bound services (dependency injection)."""

    def __init__(self, db: AsyncSession, container: Container) -> None:
        self._db = db
        self._container = container
        self._secrets = SecretsVault(db)
        self._sandbox = SandboxExecutor()
        self._security = SecurityService(db, self._secrets, self._sandbox)
        self._linux = LinuxService()
        self._voice = VoiceService(container.llm)
        self._pi = RaspberryPiService(db, self._secrets)
        self._github = GitHubResearchService(db)
        self._builder = ProjectBuilderService(container.llm)
        self._orchestrator: AgentOrchestrator | None = None

    def security(self) -> SecurityService:
        return self._security

    def linux(self) -> LinuxService:
        return self._linux

    def voice(self) -> VoiceService:
        return self._voice

    def pi(self) -> RaspberryPiService:
        return self._pi

    def github(self) -> GitHubResearchService:
        return self._github

    def builder(self) -> ProjectBuilderService:
        return self._builder

    def orchestrator(self) -> AgentOrchestrator:
        if self._orchestrator is None:
            self._orchestrator = self._container.build_orchestrator(
                self._db,
                self._security,
                self._voice,
                self._linux,
                self._pi,
                self._github,
                self._builder,
            )
        return self._orchestrator
