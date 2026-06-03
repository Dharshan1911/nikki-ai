import json
import logging
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable
from uuid import uuid4

logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"


@dataclass
class AgentMessage:
    id: str = field(default_factory=lambda: str(uuid4()))
    source: str = ""
    target: str | None = None
    task_id: str = ""
    type: MessageType = MessageType.EVENT
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_json(self) -> str:
        data = asdict(self)
        data["type"] = self.type.value
        return json.dumps(data)

    @classmethod
    def from_json(cls, raw: str) -> "AgentMessage":
        data = json.loads(raw)
        data["type"] = MessageType(data["type"])
        return cls(**data)


class MessageBus(ABC):
    @abstractmethod
    async def publish(self, channel: str, message: AgentMessage) -> None:
        pass

    @abstractmethod
    async def subscribe(
        self, channel: str, handler: Callable[[AgentMessage], Any]
    ) -> None:
        pass


class InMemoryMessageBus(MessageBus):
    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable]] = {}

    async def publish(self, channel: str, message: AgentMessage) -> None:
        for handler in self._handlers.get(channel, []):
            try:
                await handler(message) if _is_async(handler) else handler(message)
            except Exception:
                logger.exception("Handler error on channel %s", channel)

    async def subscribe(
        self, channel: str, handler: Callable[[AgentMessage], Any]
    ) -> None:
        self._handlers.setdefault(channel, []).append(handler)


class RedisMessageBus(MessageBus):
    def __init__(self, redis_url: str) -> None:
        import redis.asyncio as aioredis

        self._redis = aioredis.from_url(redis_url, decode_responses=True)
        self._pubsub = None

    async def publish(self, channel: str, message: AgentMessage) -> None:
        await self._redis.publish(channel, message.to_json())

    async def subscribe(
        self, channel: str, handler: Callable[[AgentMessage], Any]
    ) -> None:
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(channel)
        async for raw in pubsub.listen():
            if raw["type"] != "message":
                continue
            msg = AgentMessage.from_json(raw["data"])
            if _is_async(handler):
                await handler(msg)
            else:
                handler(msg)


def channel_for_task(task_id: str) -> str:
    return f"nexus:agent:{task_id}"


def _is_async(fn: Callable) -> bool:
    import asyncio

    return asyncio.iscoroutinefunction(fn)
