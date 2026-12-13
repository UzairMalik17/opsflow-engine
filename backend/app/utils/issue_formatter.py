def format_issue_summary(issue: dict, body_limit: int = 1000) -> dict:
    return {
        "number": issue["number"],
        "title": issue["title"],
        "body": (issue.get("body") or "")[:body_limit],
        "state": issue["state"],
        "labels": [label["name"] for label in issue.get("labels", [])],
        "url": issue["html_url"],
    }


def format_issue_details(
    issue: dict,
    raw_comments: list[dict],
    comment_body_limit: int = 2000,
) -> dict:
    return {
        "number": issue["number"],
        "title": issue["title"],
        "state": issue["state"],
        "state_reason": issue.get("state_reason"),
        "author": issue["user"]["login"] if issue.get("user") else None,
        "assignees": [assignee["login"] for assignee in issue.get("assignees", [])],
        "labels": [label["name"] for label in issue.get("labels", [])],
        "body": issue.get("body") or "",
        "url": issue["html_url"],
        "created_at": issue.get("created_at"),
        "updated_at": issue.get("updated_at"),
        "comments_count": issue.get("comments", len(raw_comments)),
        "comments": [
            {
                "id": comment["id"],
                "author": comment["user"]["login"] if comment.get("user") else None,
                "body": (comment.get("body") or "")[:comment_body_limit],
                "created_at": comment.get("created_at"),
            }
            for comment in raw_comments
        ],
    }


def format_issue_comment(comment: dict) -> dict:
    return {
        "id": comment["id"],
        "author": comment["user"]["login"] if comment.get("user") else None,
        "body": comment.get("body") or "",
        "url": comment["html_url"],
        "created_at": comment.get("created_at"),
    }
