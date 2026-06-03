from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class GitHubSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str | None = None
    limit: int = Field(default=10, ge=1, le=30)


class GitHubCompareRequest(BaseModel):
    repositories: list[str] = Field(..., min_length=2, max_length=10)


class RepositoryScore(BaseModel):
    full_name: str
    stars: int
    forks: int
    open_issues: int
    last_push_days: int | None
    maintenance_score: float
    recommendation_reason: str


class GitHubResearchResponse(BaseModel):
    query_id: UUID
    repositories: list[RepositoryScore]
    best_repository: RepositoryScore | None
