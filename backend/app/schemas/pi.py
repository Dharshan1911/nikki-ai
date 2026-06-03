from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PiHostCreate(BaseModel):
    name: str
    host: str
    port: int = 22
    username: str = "pi"
    ssh_key_secret_name: str | None = None
    host_key_fingerprint: str | None = None
    tags: list[str] | None = None


class PiHostResponse(BaseModel):
    id: UUID
    name: str
    host: str
    port: int
    username: str
    host_key_fingerprint: str | None
    tags: list | None
    last_seen_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PiHostFingerprintResponse(BaseModel):
    host_id: UUID
    fingerprint: str
    trusted: bool


class PiHostTrustRequest(BaseModel):
    fingerprint: str = Field(
        ...,
        description="SHA256 fingerprint from ssh-keyscan or GET .../fingerprint",
    )


class PiExecRequest(BaseModel):
    command: str
    timeout_seconds: int = Field(default=60, ge=1, le=300)


class PiDeployRequest(BaseModel):
    local_path: str
    remote_path: str


class PiSensorReadRequest(BaseModel):
    sensor_type: str = Field(..., description="gpio | i2c")
    pin_or_address: str
