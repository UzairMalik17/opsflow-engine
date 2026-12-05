from urllib.parse import urlparse


def normalize_repo_full_name(repo_input: str) -> str:
    cleaned = repo_input.strip()
    if not cleaned:
        raise ValueError("Repository cannot be empty.")

    if cleaned.startswith(("http://", "https://")):
        parsed = urlparse(cleaned)
        host = (parsed.hostname or "").lower()
        if host not in {"github.com", "www.github.com"}:
            raise ValueError("Only github.com URLs are supported.")
        path = parsed.path
    else:
        path = cleaned

    parts = [segment for segment in path.strip("/").split("/") if segment]
    if len(parts) < 2:
        raise ValueError("Expected 'owner/repo' or a GitHub repository URL.")

    owner = parts[0]
    repo = parts[1]

    repo = repo.removesuffix(".git")

    if not owner or not repo:
        raise ValueError("Invalid owner or repository name.")

    return f"{owner}/{repo}"
