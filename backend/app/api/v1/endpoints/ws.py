from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/ws/events")
async def events(websocket: WebSocket, conversation_id: str | None = None):
    await websocket.accept()
    await websocket.send_json(
        {
            "type": "connected",
            "conversation_id": conversation_id,
        }
    )
    try:
        while True:
            msg = await websocket.receive_json()
            await websocket.send_json({"type": "ack", "received": msg})
    except WebSocketDisconnect:
        pass
