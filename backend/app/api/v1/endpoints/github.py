from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.dependencies import get_db
from app.db.models.github_cache import GitHubResearchCache
from app.schemas.github import GitHubCompareRequest, GitHubResearchResponse, GitHubSearchRequest
from app.core.dependencies import get_app_container
from app.services.factory import ServiceFactory

router = APIRouter()


@router.post("/search", response_model=GitHubResearchResponse)
async def search(body: GitHubSearchRequest, db=Depends(get_db), container=Depends(get_app_container)):
    return await ServiceFactory(db, container).github().search_and_recommend(
        body.query, body.limit
    )


@router.post("/compare", response_model=GitHubResearchResponse)
async def compare(body: GitHubCompareRequest, db=Depends(get_db), container=Depends(get_app_container)):
    return await ServiceFactory(db, container).github().compare_repositories(body.repositories)


@router.get("/recommendations/{query_id}", response_model=GitHubResearchResponse)
async def get_recommendation(query_id: UUID, db=Depends(get_db)):
    result = await db.execute(
        select(GitHubResearchCache).where(GitHubResearchCache.id == query_id)
    )
    cache = result.scalar_one_or_none()
    if not cache:
        raise HTTPException(status_code=404, detail="Research not found")
    from app.schemas.github import RepositoryScore

    repos = [RepositoryScore(**r) for r in cache.results.get("repositories", [])]
    best = RepositoryScore(**cache.recommendation) if cache.recommendation else None
    return GitHubResearchResponse(query_id=cache.id, repositories=repos, best_repository=best)
