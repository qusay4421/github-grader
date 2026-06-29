"""Collect a user's public GitHub data through the REST API.

Stdlib only (urllib). A token lifts the rate limit from 60 to 5000 requests/hour and
is read from GITHUB_TOKEN. Only public, owned data is fetched; the grader is honest
that it cannot see private repos or contributions to other orgs.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"

# Root-level filenames that signal real project hygiene, matched case-insensitively.
TEST_DIRS = {"test", "tests", "spec", "specs", "__tests__"}
CI_MARKERS = {".github", ".gitlab-ci.yml", ".travis.yml", "jenkinsfile", "azure-pipelines.yml"}
MANIFESTS = {
    "package.json", "requirements.txt", "pyproject.toml", "setup.py", "go.mod",
    "cargo.toml", "pom.xml", "build.gradle", "gemfile", "composer.json", "makefile",
}
# Repo names that usually mean tutorial-following or throwaway, not original work.
TUTORIAL_HINTS = ("tutorial", "learning", "practice", "demo", "test-repo", "hello-world",
                  "bootcamp", "course", "exercise", "clone", "todo-app", "first-")


class UserNotFound(Exception):
    pass


def parse_username(s: str) -> str:
    s = s.strip().rstrip("/")
    m = re.search(r"github\.com/([^/?#]+)", s)
    return m.group(1) if m else s


def _token() -> str | None:
    t = os.environ.get("GITHUB_TOKEN")
    if t:
        return t
    p = os.path.expanduser("~/.config/openclaw-secrets/github_token")
    return open(p).read().strip() if os.path.exists(p) else None


def _get(path: str, token: str | None, params: dict | None = None):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-grader",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UserNotFound(path)
        if e.code == 403 and "rate limit" in e.read().decode("utf8", "ignore").lower():
            raise RuntimeError("GitHub rate limit hit; set GITHUB_TOKEN for 5000/hour")
        raise


def _repo_detail(user: str, repo: dict, token: str | None) -> dict:
    """Fetch the root file listing and a sample of commit messages for one repo."""
    name = repo["name"]
    files = []
    try:
        contents = _get(f"/repos/{user}/{name}/contents/", token)
        files = [c["name"].lower() for c in contents] if isinstance(contents, list) else []
    except (UserNotFound, RuntimeError):
        pass

    messages = []
    try:
        commits = _get(f"/repos/{user}/{name}/commits", token, {"per_page": 15})
        messages = [c["commit"]["message"].splitlines()[0] for c in commits if c.get("commit")]
    except (UserNotFound, RuntimeError):
        pass

    return {
        "name": name,
        "has_readme": any(f.startswith("readme") for f in files),
        "has_tests": any(f in TEST_DIRS for f in files) or any("test" in f for f in files),
        "has_ci": any(f in CI_MARKERS for f in files),
        "has_manifest": any(f in MANIFESTS for f in files),
        "commit_messages": messages,
    }


def collect(username_or_url: str, top_n: int = 8, token: str | None = None) -> dict:
    """Return everything the analyzer needs: profile, all owned repos, deeper detail on
    the top original repos, and whether a profile README exists."""
    user = parse_username(username_or_url)
    token = token or _token()

    profile = _get(f"/users/{user}", token)
    if profile.get("type") == "Organization":
        raise UserNotFound(f"{user} is an organization, not a user")

    repos: list[dict] = []
    for page in range(1, 6):  # cap at 500 repos; more than enough signal
        batch = _get(f"/users/{user}/repos", token,
                     {"per_page": 100, "page": page, "sort": "pushed", "type": "owner"})
        repos.extend(batch)
        if len(batch) < 100:
            break

    # Deeper detail on the strongest original repos (by stars, then recency).
    originals = [r for r in repos if not r.get("fork")]
    ranked = sorted(originals, key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")), reverse=True)
    details = {r["name"]: _repo_detail(user, r, token) for r in ranked[:top_n]}

    has_profile_readme = False
    try:
        _get(f"/repos/{user}/{user}/readme", token)
        has_profile_readme = True
    except (UserNotFound, RuntimeError):
        pass

    return {
        "profile": profile,
        "repos": repos,
        "details": details,
        "has_profile_readme": has_profile_readme,
    }
