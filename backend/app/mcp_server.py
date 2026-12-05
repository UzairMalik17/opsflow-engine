from typing import Literal

from fastmcp import FastMCP

from app.services.github import add_issue_labels, github_issues

mcp = FastMCP("OpsFlow GitHub Issues")


@mcp.tool(annotations={"readOnlyHint": True})
async def fetch_issues(
    repo: str,
    state: Literal["open", "closed", "all"] = "open",
    limit: int = 20,
) -> list[dict]:
    return await github_issues(repo_input=repo, state=state, limit=limit)


@mcp.tool()
async def add_github_issues_labels(
    repo_input: str,
    issue_number: int,
    labels: list[str],
) -> dict:
    return await add_issue_labels(
        repo_input=repo_input, issue_number=issue_number, labels=labels
    )


if __name__ == "__main__":
    mcp.run()
