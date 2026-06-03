from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.github.service import GitHubResearchService


class GitHubResearchAgent(BaseAgent):
    name = "github_research"

    def __init__(self, github: GitHubResearchService) -> None:
        self._github = github

    async def execute(self, context: AgentContext) -> AgentResult:
        query = context.message
        if "compare" in context.message.lower():
            repos = self._extract_repos(context.message)
            if len(repos) >= 2:
                result = await self._github.compare_repositories(repos)
                best = result.best_repository
                output = (
                    f"Best repository: {best.full_name} (score {best.maintenance_score:.2f})"
                    if best
                    else "Comparison complete."
                )
                return AgentResult(success=True, output=output, data=result.model_dump())

        result = await self._github.search_and_recommend(query)
        best = result.best_repository
        output = (
            f"Recommended: {best.full_name} — {best.recommendation_reason}"
            if best
            else "No strong recommendation from search results."
        )
        return AgentResult(
            success=True,
            output=output,
            data={"query_id": str(result.query_id), "repositories": [r.model_dump() for r in result.repositories]},
        )

    def can_handle(self, message: str) -> float:
        keywords = ["github", "repository", "repo", "compare", "stars", "open source"]
        hits = sum(1 for k in keywords if k in message.lower())
        return min(1.0, hits * 0.35)

    def _extract_repos(self, message: str) -> list[str]:
        import re

        return re.findall(r"[\w.-]+/[\w.-]+", message)
