from fastapi import APIRouter

from app.api.v1.endpoints import (
    builder,
    conversations,
    github,
    linux,
    orchestrator,
    pi,
    security,
    voice,
    ws,
)

api_router = APIRouter()
api_router.include_router(orchestrator.router, prefix="/orchestrator", tags=["orchestrator"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(voice.router, prefix="/voice", tags=["voice"])
api_router.include_router(linux.router, prefix="/linux", tags=["linux"])
api_router.include_router(pi.router, prefix="/pi", tags=["pi"])
api_router.include_router(github.router, prefix="/github", tags=["github"])
api_router.include_router(builder.router, prefix="/builder", tags=["builder"])
api_router.include_router(security.router, prefix="/security", tags=["security"])
api_router.include_router(ws.router, tags=["websocket"])
