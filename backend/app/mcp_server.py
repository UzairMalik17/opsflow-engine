from typing import Literal

from fastmcp import FastMCP

from app.services.github import (
    add_issue_comment,
    add_issue_labels,
    create_issue,
    create_label,
    get_issue_details,
    github_issues,
    list_repo_labels,
    remove_issue_label,
)
from app.utils.github_auth import get_github_token

mcp = FastMCP("OpsFlow")


@mcp.tool(annotations={"readOnlyHint": True})
async def fetch_issues(
    repo: str,
    state: Literal["open", "closed", "all"] = "open",
    labels: list[str] | None = None,
    limit: int = 20,
) -> list[dict]:
    token = get_github_token()
    return await github_issues(
        repo_input=repo, state=state, labels=labels, limit=limit, token=token
    )


@mcp.tool()
async def add_github_issues_labels(
    repo_input: str,
    issue_number: int,
    labels: list[str],
) -> dict:
    token = get_github_token()
    return await add_issue_labels(
        repo_input=repo_input, issue_number=issue_number, labels=labels, token=token
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def remove_github_issue_label(
    repo_input: str,
    issue_number: int,
    label: str,
) -> dict:
    token = get_github_token()
    return await remove_issue_label(
        repo_input=repo_input,
        issue_number=issue_number,
        label=label,
        token=token,
    )


@mcp.tool(annotations={"readOnlyHint": True})
async def get_github_issue_details(
    repo: str,
    issue_number: int,
    comment_limit: int = 20,
) -> dict:
    token = get_github_token()
    return await get_issue_details(
        repo_input=repo,
        issue_number=issue_number,
        comment_limit=comment_limit,
        token=token,
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def add_github_issue_comment(
    repo: str,
    issue_number: int,
    body: str,
) -> dict:
    token = get_github_token()
    return await add_issue_comment(
        repo_input=repo,
        issue_number=issue_number,
        body=body,
        token=token,
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def create_github_issue(
    repo: str,
    title: str,
    body: str | None = None,
    labels: list[str] | None = None,
    assignees: list[str] | None = None,
) -> dict:
    token = get_github_token()
    return await create_issue(
        repo_input=repo,
        title=title,
        body=body,
        labels=labels,
        assignees=assignees,
        token=token,
    )


@mcp.tool(annotations={"readOnlyHint": False})
async def create_github_label(
    repo: str,
    name: str,
    color: str,
    description: str | None = None,
) -> dict:
    token = get_github_token()
    return await create_label(
        repo_input=repo,
        name=name,
        color=color,
        description=description,
        token=token,
    )


@mcp.tool(annotations={"readOnlyHint": True})
async def list_github_labels(
    repo: str,
    limit: int = 100,
) -> dict:
    token = get_github_token()
    return await list_repo_labels(
        repo_input=repo,
        token=token,
        limit=limit,
    )


if __name__ == "__main__":
    mcp.run()
