from typing import Literal

from fastmcp import FastMCP

from app.services.github_issues import fetch_github_issues

mcp = FastMCP("OpsFlow GitHub Issues")


@mcp.tool(annotations={"readOnlyHint": True})
async def fetch_issues(
    repo: str,
    state: Literal["open", "closed", "all"] = "open",
    limit: int = 20,
) -> list[dict]:
    return await fetch_github_issues(repo_input=repo, state=state, limit=limit)


if __name__ == "__main__":
    mcp.run()
