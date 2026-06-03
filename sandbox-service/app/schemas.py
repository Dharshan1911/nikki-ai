from pydantic import BaseModel, Field


class SandboxRunRequest(BaseModel):
    language: str = "python"
    code: str
    timeout_seconds: int = Field(default=30, ge=1, le=300)


class SandboxRunResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int
