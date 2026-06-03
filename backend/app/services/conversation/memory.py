from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.conversation import Conversation, Message


class ConversationMemoryService:
    async def append_user_message(
        self, db: AsyncSession, conversation_id: UUID, content: str
    ) -> Message:
        msg = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            role="user",
            content=content,
        )
        db.add(msg)
        await db.flush()
        return msg

    async def append_assistant_message(
        self,
        db: AsyncSession,
        conversation_id: UUID,
        content: str,
        agent_name: str | None = None,
    ) -> Message:
        msg = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            agent_name=agent_name,
        )
        db.add(msg)
        await db.flush()
        return msg

    async def get_recent_messages(
        self, db: AsyncSession, conversation_id: UUID, limit: int = 20
    ) -> list[dict[str, str]]:
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(reversed(result.scalars().all()))
        return [{"role": m.role, "content": m.content} for m in messages]

    async def get_conversation(
        self, db: AsyncSession, conversation_id: UUID
    ) -> Conversation | None:
        result = await db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()
