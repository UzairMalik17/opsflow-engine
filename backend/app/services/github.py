import asyncio
import os
from typing import Literal
from urllib.parse import quote

import httpx

from app.utils.issue_formatter import format_issue_details
from app.utils.repo_parser import format_issue_comment, normalize_repo_full_name


async def github_issues(
    repo_input: str,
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
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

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
) -> dict:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_labels = [label.strip() for label in labels if label and label.strip()]
    if not cleaned_labels:
        raise ValueError("At least one non-empty label is required.")

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required to add labels to GitHub issues.")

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
    github_token: str | None = None,
) -> dict:
    repo_full_name = normalize_repo_full_name(repo_input)
    owner, repo = repo_full_name.split("/", 1)

    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_label = label.strip()
    if not cleaned_label:
        raise ValueError("Label name cannot be empty.")

    token = github_token or os.getenv("GITHUB_TOKEN")
    if not token:
        raise RuntimeError(
            "GITHUB_TOKEN is required to remove labels from GitHub issues."
        )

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
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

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
) -> dict:
    """Post a new comment on a GitHub issue."""
    if issue_number < 1:
        raise ValueError("issue_number must be a positive integer.")

    cleaned_body = body.strip()
    if not cleaned_body:
        raise ValueError("Comment body cannot be empty.")

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise ValueError("GITHUB_TOKEN is required to post comments on GitHub.")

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
