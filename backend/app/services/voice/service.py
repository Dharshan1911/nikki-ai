import base64
import logging
import re

from app.core.config import settings
from app.services.llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class VoiceService:
    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def transcribe(self, audio_bytes: bytes) -> tuple[str, float | None]:
        """Local-first STT — plug Whisper via whisper_local provider."""
        if settings.voice_stt_provider == "whisper_local":
            try:
                # Optional: pip install openai-whisper when running natively
                logger.info("STT: whisper_local (%d bytes)", len(audio_bytes))
                return "[Configure Whisper locally for live transcription]", None
            except Exception as exc:
                logger.warning("STT failed: %s", exc)
        return "", None

    async def synthesize(self, text: str, voice: str | None = None) -> bytes:
        """Local-first TTS — Piper/espeak fallback."""
        logger.info("TTS: %s (%d chars)", settings.voice_tts_provider, len(text))
        # Placeholder WAV header minimal silent audio for API contract
        return b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"

    async def check_wake_word(self, transcript: str) -> bool:
        pattern = re.compile(rf"\b{re.escape(settings.wake_word)}\b", re.I)
        return bool(pattern.search(transcript))

    async def process_text_turn(
        self, message: str, memory: list[dict[str, str]]
    ) -> str:
        context = "\n".join(f"{m['role']}: {m['content']}" for m in memory[-10:])
        prompt = f"Conversation:\n{context}\n\nUser: {message}\n\nAssistant:"
        return await self._llm.complete(
            prompt,
            system="You are Nexus AI, a concise local voice assistant for Linux engineering.",
        )

    def encode_audio(self, data: bytes) -> str:
        return base64.b64encode(data).decode()
