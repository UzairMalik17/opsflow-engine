import os

from fastmcp.server.dependencies import get_http_headers


class GitHubAuthorizationError(ValueError):
    pass


def get_github_token() -> str:
    headers = get_http_headers(include={"authorization"}) or {}
    auth_header = headers.get("authorization", "").strip()

    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token

    env_token = os.getenv("GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token

    raise GitHubAuthorizationError(
        "No GitHub authorization provided. Send an 'Authorization: Bearer <token>' "
        "header on the MCP request or set GITHUB_TOKEN in your local environment."
    )
