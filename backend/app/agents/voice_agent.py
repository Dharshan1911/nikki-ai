from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.voice.service import VoiceService


class VoiceAgent(BaseAgent):
    name = "voice"

    def __init__(self, voice_service: VoiceService) -> None:
        self._voice = voice_service

    async def execute(self, context: AgentContext) -> AgentResult:
        response = await self._voice.process_text_turn(
            context.message,
            memory=context.memory,
        )
        return AgentResult(success=True, output=response, data={"channel": "voice"})

    def can_handle(self, message: str) -> float:
        keywords = ["speak", "say", "voice", "listen", "wake", "hear"]
        hits = sum(1 for k in keywords if k in message.lower())
        return min(1.0, hits * 0.35)
