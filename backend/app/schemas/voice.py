from pydantic import BaseModel, Field


class TranscribeResponse(BaseModel):
    text: str
    confidence: float | None = None


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    voice: str | None = None


class SynthesizeResponse(BaseModel):
    audio_base64: str
    format: str = "wav"


class WakeCheckResponse(BaseModel):
    detected: bool
    wake_word: str
