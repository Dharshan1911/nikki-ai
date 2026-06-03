from app.agents.base import BaseAgent


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        self._agents[agent.name] = agent

    def get(self, name: str) -> BaseAgent | None:
        return self._agents.get(name)

    def all(self) -> list[BaseAgent]:
        return list(self._agents.values())

    def resolve(self, message: str, preferred: str | None = None) -> BaseAgent | None:
        if preferred and preferred in self._agents:
            return self._agents[preferred]
        scored = [(a, a.can_handle(message)) for a in self._agents.values()]
        scored.sort(key=lambda x: x[1], reverse=True)
        if scored and scored[0][1] > 0.2:
            return scored[0][0]
        return self._agents.get("orchestrator")
