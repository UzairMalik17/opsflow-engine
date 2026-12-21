import asyncio
import re
from typing import Literal
from urllib.parse import quote

import httpx

from app.utils.issue_formatter import format_issue_comment, format_issue_details
from app.utils.repo_parser import normalize_repo_full_name


async def github_issues(
    repo_input: str,
    token: str,
    state: Literal["open", "closed", "all"] = "open",
    labels: list[str] | None = None,
    limit: int = 20,
) -> list[dict]:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    bounded_limit = min(max(limit, 1), 100)
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    params = {
        "state": state,
        "per_page": bounded_limit,
    }

    if labels:
        cleaned_labels = [label.strip() for label in labels if label and label.strip()]
        if cleaned_labels:
            params["labels"] = ",".join(cleaned_labels)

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


async def add_issue_labels(
    repo_input: str,
    issue_number: int,
    labels: list[str],
    token: str,
) -> dict:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_labels = [label.strip() for label in labels if label and label.strip()]
    if not cleaned_labels:
        raise ValueError("At least one non-empty label is required.")

    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/labels"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            url, headers=headers, json={"labels": cleaned_labels}
        )
        response.raise_for_status()
        updated_labels = response.json()

    return {
        "repo": repo_full_name,
        "issue_number": issue_number,
        "added_labels": cleaned_labels,
        "current_labels": [item["name"] for item in updated_labels],
    }


async def remove_issue_label(
    repo_input: str,
    issue_number: int,
    label: str,
    token: str,
) -> dict:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_label = label.strip()
    if not cleaned_label:
        raise ValueError("Label name cannot be empty.")

    encoded_label = quote(cleaned_label, safe="")
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/labels/{encoded_label}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.delete(url, headers=headers)
        response.raise_for_status()
        remaining_labels = response.json()

    return {
        "repo": repo_full_name,
        "issue_number": issue_number,
        "removed_label": cleaned_label,
        "remaining_labels": [item["name"] for item in remaining_labels],
    }


async def get_issue_details(
    repo_input: str,
    issue_number: int,
    token: str,
    comment_limit: int = 20,
) -> dict:
    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)
    bounded_comments = min(max(comment_limit, 1), 100)

    issue_url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}"
    comments_url = f"{issue_url}/comments"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        issue_resp, comments_resp = await asyncio.gather(
            client.get(issue_url, headers=headers),
            client.get(
                comments_url,
                headers=headers,
                params={"per_page": bounded_comments},
            ),
        )
        issue_resp.raise_for_status()
        comments_resp.raise_for_status()

        issue = issue_resp.json()
        raw_comments = comments_resp.json()

    if "pull_request" in issue:
        raise ValueError(f"#{issue_number} is a pull request, not an issue.")

    return format_issue_details(issue, raw_comments)


async def add_issue_comment(
    repo_input: str,
    issue_number: int,
    body: str,
    token: str,
) -> dict:
    """Post a new comment on a GitHub issue."""
    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_body = body.strip()
    if not cleaned_body:
        raise ValueError("Comment body cannot be empty.")

    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            url,
            headers=headers,
            json={"body": cleaned_body},
        )
        response.raise_for_status()
        created_comment = response.json()

    return format_issue_comment(created_comment)


async def create_issue(
    repo_input: str,
    title: str,
    token: str,
    body: str | None = None,
    labels: list[str] | None = None,
    assignees: list[str] | None = None,
) -> dict:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("title must not be empty.")

    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    url = f"https://api.github.com/repos/{owner}/{repo}/issues"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    payload: dict[str, object] = {"title": clean_title}
    if body is not None:
        payload["body"] = body
    if labels:
        payload["labels"] = labels
    if assignees:
        payload["assignees"] = assignees

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        created_issue = response.json()

    return {
        "number": created_issue["number"],
        "title": created_issue["title"],
        "state": created_issue["state"],
        "url": created_issue["html_url"],
        "labels": [label["name"] for label in created_issue.get("labels", [])],
        "assignees": [user["login"] for user in created_issue.get("assignees", [])],
    }


_HEX_COLOR_RE = re.compile(r"^[0-9a-fA-F]{6}$")


async def create_label(
    repo_input: str,
    name: str,
    color: str,
    token: str,
    description: str | None = None,
) -> dict:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("name must not be empty.")

    clean_color = color.strip().lstrip("#")
    if not _HEX_COLOR_RE.match(clean_color):
        raise ValueError(
            "color must be a 6-character hex code (e.g. 'd73a4a' or '#d73a4a')."
        )

    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    url = f"https://api.github.com/repos/{owner}/{repo}/labels"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    payload: dict[str, object] = {
        "name": clean_name,
        "color": clean_color.lower(),
    }
    if description is not None:
        payload["description"] = description

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        created = response.json()

    return {
        "name": created["name"],
        "color": created["color"],
        "description": created.get("description"),
    }


async def list_repo_labels(
    repo_input: str,
    token: str,
    limit: int = 100,
) -> dict:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)
    bounded_limit = min(max(limit, 1), 100)

    url = f"https://api.github.com/repos/{owner}/{repo}/labels"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            url,
            headers=headers,
            params={"per_page": bounded_limit},
        )
        response.raise_for_status()
        raw_labels = response.json()

    labels = [
        {
            "name": item["name"],
            "color": item["color"],
            "description": item.get("description"),
        }
        for item in raw_labels
    ]

    return {
        "repo": repo_full_name,
        "count": len(labels),
        "truncated": len(labels) == bounded_limit,
        "labels": labels,
    }
