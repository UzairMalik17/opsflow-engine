from typing import Literal

from fastmcp import FastMCP

from app.services.github import (
    add_issue_comment,
    add_issue_labels,
    get_issue_details,
    github_issues,
    remove_issue_label,
)

mcp = FastMCP("OpsFlow GitHub Issues")


@mcp.tool(annotations={"readOnlyHint": True})
async def fetch_issues(
    repo: str,
    state: Literal["open", "closed", "all"] = "open",
    labels: list[str] | None = None,
    limit: int = 20,
) -> list[dict]:
    return await github_issues(repo_input=repo, state=state, labels=labels, limit=limit)


@mcp.tool()
async def add_github_issues_labels(
    repo_input: str,
    issue_number: int,
    labels: list[str],
) -> dict:
    return await add_issue_labels(
        repo_input=repo_input, issue_number=issue_number, labels=labels
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def remove_github_issue_label(
    repo_input: str,
    issue_number: int,
    label: str,
) -> dict:
    return await remove_issue_label(
        repo_input=repo_input,
        issue_number=issue_number,
        label=label,
    )


@mcp.tool(annotations={"readOnlyHint": True})
async def get_github_issue_details(
    repo: str,
    issue_number: int,
    comment_limit: int = 20,
) -> dict:
    return await get_issue_details(
        repo_input=repo,
        issue_number=issue_number,
        comment_limit=comment_limit,
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def add_github_issue_comment(
    repo: str,
    issue_number: int,
    body: str,
) -> dict:
    return await add_issue_comment(
        repo_input=repo,
        issue_number=issue_number,
        body=body,
    )


if __name__ == "__main__":
    mcp.run()
