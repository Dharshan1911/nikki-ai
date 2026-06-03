from pydantic import BaseModel, Field


class FileListResponse(BaseModel):
    path: str
    entries: list[dict]


class FileReadRequest(BaseModel):
    path: str


class FileWriteRequest(BaseModel):
    path: str
    content: str


class TerminalExecRequest(BaseModel):
    command: str
    cwd: str | None = None
    timeout_seconds: int = Field(default=60, ge=1, le=600)


class TerminalExecResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int


class AppLaunchRequest(BaseModel):
    application: str
    args: list[str] = Field(default_factory=list)


class SystemMetricsResponse(BaseModel):
    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    disk_percent: float
    load_average: list[float]
