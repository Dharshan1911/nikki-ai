from fastapi import APIRouter, Depends, File, UploadFile, WebSocket

from app.core.dependencies import get_app_container, get_db
from app.schemas.voice import SynthesizeRequest, SynthesizeResponse, TranscribeResponse, WakeCheckResponse
from app.services.factory import ServiceFactory

router = APIRouter()


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    audio: UploadFile = File(...),
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    data = await audio.read()
    voice = ServiceFactory(db, container).voice()
    text, confidence = await voice.transcribe(data)
    return TranscribeResponse(text=text, confidence=confidence)


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize(
    body: SynthesizeRequest,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    voice = ServiceFactory(db, container).voice()
    audio = await voice.synthesize(body.text, body.voice)
    return SynthesizeResponse(audio_base64=voice.encode_audio(audio))


@router.post("/wake/check", response_model=WakeCheckResponse)
async def wake_check(
    transcript: str,
    db=Depends(get_db),
    container=Depends(get_app_container),
):
    from app.core.config import settings

    voice = ServiceFactory(db, container).voice()
    detected = await voice.check_wake_word(transcript)
    return WakeCheckResponse(detected=detected, wake_word=settings.wake_word)


@router.websocket("/stream")
async def voice_stream(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"type": "ready", "message": "Voice stream connected"})
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "transcript":
                await websocket.send_json(
                    {"type": "response", "content": f"Received: {data.get('text', '')}"}
                )
    except Exception:
        pass
