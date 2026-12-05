import os
from typing import Literal

import httpx

from app.utils.repo_parser import normalize_repo_full_name


async def fetch_github_issues(
    repo_input: str,
    state: Literal["open", "closed", "all"] = "open",
    limit: int = 20,
) -> list[dict]:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    bounded_limit = min(max(limit, 1), 100)
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    params = {
        "state": state,
        "per_page": bounded_limit,
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        raw_items = response.json()

    issues_only = [item for item in raw_items if "pull_request" not in item]

    return [
        {
            "number": issue["number"],
            "title": issue["title"],
            "body": (issue.get("body") or "")[:1000],
            "state": issue["state"],
            "labels": [label["name"] for label in issue.get("labels", [])],
            "url": issue["html_url"],
        }
        for issue in issues_only[:bounded_limit]
    ]
