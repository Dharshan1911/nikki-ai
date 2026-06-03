from enum import Enum
from uuid import UUID

from pydantic import BaseModel


class ActionRisk(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ActionType(str, Enum):
    FILE_READ = "file_read"
    FILE_WRITE = "file_write"
    TERMINAL_EXEC = "terminal_exec"
    APP_LAUNCH = "app_launch"
    SSH_EXEC = "ssh_exec"
    SANDBOX_RUN = "sandbox_run"
    SECRET_ACCESS = "secret_access"


class CheckResult(BaseModel):
    approved: bool
    requires_approval: bool = False
    approval_id: UUID | None = None
    message: str = ""
