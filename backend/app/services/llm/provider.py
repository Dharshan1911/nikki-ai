import logging
from abc import ABC, abstractmethod

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str, system: str | None = None) -> str:
        pass


class OllamaProvider(LLMProvider):
    async def complete(self, prompt: str, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{settings.llm_base_url}/api/chat",
                    json={"model": settings.llm_model, "messages": messages, "stream": False},
                )
                resp.raise_for_status()
                return resp.json().get("message", {}).get("content", "")
        except Exception as exc:
            logger.warning("Ollama unavailable: %s", exc)
            return f"[LLM offline] Echo: {prompt[:500]}"


class StubLLMProvider(LLMProvider):
    async def complete(self, prompt: str, system: str | None = None) -> str:
        return f"Analysis complete for: {prompt[:200]}..."


def create_llm_provider() -> LLMProvider:
    if settings.llm_provider == "ollama":
        return OllamaProvider()
    return StubLLMProvider()
