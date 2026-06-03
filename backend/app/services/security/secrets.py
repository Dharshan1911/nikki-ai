import base64
import logging

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.secret import SecretVault

logger = logging.getLogger(__name__)


class SecretsVault:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        key = settings.nexus_secret_key.encode()[:32].ljust(32, b"0")
        fernet_key = base64.urlsafe_b64encode(key)
        self._fernet = Fernet(fernet_key)

    async def store(self, name: str, value: str, description: str | None = None) -> SecretVault:
        encrypted = self._fernet.encrypt(value.encode()).decode()
        result = await self._db.execute(select(SecretVault).where(SecretVault.name == name))
        existing = result.scalar_one_or_none()
        if existing:
            existing.encrypted_value = encrypted
            existing.description = description
            return existing
        secret = SecretVault(name=name, encrypted_value=encrypted, description=description)
        self._db.add(secret)
        await self._db.flush()
        return secret

    async def get(self, name: str) -> str | None:
        result = await self._db.execute(select(SecretVault).where(SecretVault.name == name))
        row = result.scalar_one_or_none()
        if not row:
            return None
        try:
            return self._fernet.decrypt(row.encrypted_value.encode()).decode()
        except InvalidToken:
            logger.error("Failed to decrypt secret %s", name)
            return None

    async def list_names(self) -> list[SecretVault]:
        result = await self._db.execute(select(SecretVault).order_by(SecretVault.name))
        return list(result.scalars().all())
