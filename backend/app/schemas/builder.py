from typing import Any

from pydantic import BaseModel, Field


class BuilderAnalyzeRequest(BaseModel):
    request: str = Field(..., min_length=1)
    constraints: dict[str, Any] | None = None


class ArchitecturePlan(BaseModel):
    name: str
    description: str
    stack: list[str]
    modules: list[dict[str, str]]
    estimated_files: int


class BuilderAnalyzeResponse(BaseModel):
    plan: ArchitecturePlan


class BuilderGenerateRequest(BaseModel):
    plan: ArchitecturePlan
    output_dir: str | None = None


class BuilderGenerateResponse(BaseModel):
    project_path: str
    files_created: list[str]


class BuilderDocsRequest(BaseModel):
    project_path: str
