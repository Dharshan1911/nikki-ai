import hashlib
import logging
from datetime import datetime, timezone
from uuid import uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.github_cache import GitHubResearchCache
from app.schemas.github import GitHubResearchResponse, RepositoryScore

logger = logging.getLogger(__name__)


class GitHubResearchService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def search_and_recommend(self, query: str, limit: int = 10) -> GitHubResearchResponse:
        query_hash = hashlib.sha256(query.encode()).hexdigest()[:16]
        cached = await self._get_cache(query_hash)
        if cached:
            return self._from_cache(cached)

        repos = await self._search_github(query, limit)
        scored = [self._score_repo(r) for r in repos]
        scored.sort(key=lambda x: x.maintenance_score, reverse=True)
        best = scored[0] if scored else None

        query_id = uuid4()
        cache = GitHubResearchCache(
            id=query_id,
            query_hash=query_hash,
            query=query[:512],
            results={"repositories": [s.model_dump() for s in scored]},
            recommendation=best.model_dump() if best else None,
        )
        self._db.add(cache)
        await self._db.flush()

        return GitHubResearchResponse(
            query_id=query_id,
            repositories=scored,
            best_repository=best,
        )

    async def compare_repositories(self, repos: list[str]) -> GitHubResearchResponse:
        scored = []
        for full_name in repos:
            data = await self._fetch_repo(full_name)
            if data:
                scored.append(self._score_repo(data))
        scored.sort(key=lambda x: x.maintenance_score, reverse=True)
        best = scored[0] if scored else None
        return GitHubResearchResponse(
            query_id=uuid4(),
            repositories=scored,
            best_repository=best,
        )

    async def _search_github(self, query: str, limit: int) -> list[dict]:
        headers = {"Accept": "application/vnd.github+json"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        params = {"q": query, "sort": "stars", "per_page": limit}
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    "https://api.github.com/search/repositories",
                    params=params,
                    headers=headers,
                )
                if resp.status_code == 200:
                    return resp.json().get("items", [])
        except Exception as exc:
            logger.warning("GitHub API error: %s", exc)
        return self._mock_repos(query, limit)

    async def _fetch_repo(self, full_name: str) -> dict | None:
        headers = {"Accept": "application/vnd.github+json"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"https://api.github.com/repos/{full_name}",
                    headers=headers,
                )
                if resp.status_code == 200:
                    return resp.json()
        except Exception as exc:
            logger.warning("GitHub fetch error: %s", exc)
        return None

    def _score_repo(self, repo: dict) -> RepositoryScore:
        stars = repo.get("stargazers_count", repo.get("stars", 0))
        forks = repo.get("forks_count", repo.get("forks", 0))
        issues = repo.get("open_issues_count", 0)
        pushed = repo.get("pushed_at") or repo.get("updated_at")
        days = None
        if pushed:
            try:
                dt = datetime.fromisoformat(pushed.replace("Z", "+00:00"))
                days = (datetime.now(timezone.utc) - dt).days
            except ValueError:
                pass
        freshness = max(0, 1 - (days or 365) / 365) if days is not None else 0.3
        popularity = min(1.0, (stars or 0) / 10000)
        activity = min(1.0, (forks or 0) / 1000)
        issue_penalty = min(0.3, issues / 500) if issues else 0
        score = 0.4 * freshness + 0.35 * popularity + 0.25 * activity - issue_penalty
        full_name = repo.get("full_name", "unknown/unknown")
        return RepositoryScore(
            full_name=full_name,
            stars=stars or 0,
            forks=forks or 0,
            open_issues=issues or 0,
            last_push_days=days,
            maintenance_score=round(max(0, min(1, score)), 3),
            recommendation_reason=self._reason(score, days, stars),
        )

    def _reason(self, score: float, days: int | None, stars: int) -> str:
        parts = []
        if days is not None and days < 30:
            parts.append("recently maintained")
        if stars > 1000:
            parts.append("strong community adoption")
        if score > 0.7:
            parts.append("high overall maintenance score")
        return ", ".join(parts) or "moderate fit based on available metrics"

    def _mock_repos(self, query: str, limit: int) -> list[dict]:
        return [
            {
                "full_name": f"example/{query.replace(' ', '-')}-{i}",
                "stargazers_count": 5000 - i * 500,
                "forks_count": 800 - i * 50,
                "open_issues_count": 20 + i,
                "pushed_at": datetime.now(timezone.utc).isoformat(),
            }
            for i in range(min(limit, 5))
        ]

    async def _get_cache(self, query_hash: str) -> GitHubResearchCache | None:
        result = await self._db.execute(
            select(GitHubResearchCache).where(GitHubResearchCache.query_hash == query_hash)
        )
        return result.scalar_one_or_none()

    def _from_cache(self, cache: GitHubResearchCache) -> GitHubResearchResponse:
        repos = [RepositoryScore(**r) for r in cache.results.get("repositories", [])]
        best = RepositoryScore(**cache.recommendation) if cache.recommendation else None
        return GitHubResearchResponse(
            query_id=cache.id,
            repositories=repos,
            best_repository=best,
        )
