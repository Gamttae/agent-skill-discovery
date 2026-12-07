"""Search GitHub for popular agent skills and list installed ones.

Queries the GitHub repository search API for skills matching a job,
ranked by stars, and lists the skills already installed in the
agent's skills folders so you never install the same one twice.

Stars are a popularity signal, not a safety signal. Always read a
skill's SKILL.md and its scripts before installing it.

Exit codes: 0 = results found, 1 = usage error, 2 = API failure.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://api.github.com/search/repositories"
AGENT_FOLDERS = {
    "claude": ".claude/skills",
    "codex": ".codex/skills",
    "gemini": ".gemini/skills",
}


def search_github(query: str, token: str | None = None, per_page: int = 10) -> dict:
    """Run a GitHub repo search; returns the parsed JSON or an error dict."""
    params = urllib.parse.urlencode(
        {"q": query, "sort": "stars", "order": "desc", "per_page": per_page}
    )
    request = urllib.request.Request(f"{API_URL}?{params}")
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("User-Agent", "agent-skill-discovery")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return {"error": f"GitHub API returned {exc.code}", "items": []}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"error": str(exc), "items": []}


def parse_results(payload: dict) -> list[dict]:
    """Normalize search items into a small, comparable shape."""
    results = []
    seen: set[str] = set()
    for item in payload.get("items", []):
        full_name = item.get("full_name", "")
        if not full_name or full_name in seen:
            continue
        seen.add(full_name)
        results.append(
            {
                "name": item.get("name", ""),
                "full_name": full_name,
                "stars": item.get("stargazers_count", 0),
                "description": item.get("description") or "",
                "url": item.get("html_url", ""),
                "license": (item.get("license") or {}).get("spdx_id") or "unknown",
                "updated": item.get("updated_at", "")[:10],
            }
        )
    return sorted(results, key=lambda r: -r["stars"])


def find_skills(query: str, token: str | None = None, min_stars: int = 0, limit: int = 10) -> list[dict]:
    payload = search_github(query, token=token, per_page=limit)
    if "error" in payload:
        raise RuntimeError(payload["error"])
    return [r for r in parse_results(payload) if r["stars"] >= min_stars][:limit]


def list_installed(agent: str = "claude", home: pathlib.Path | None = None) -> list[str]:
    """Skill folder names already installed for one agent."""
    root = (home or pathlib.Path.home()) / AGENT_FOLDERS[agent]
    if not root.is_dir():
        return []
    return sorted(
        p.name
        for p in root.iterdir()
        if p.is_dir() and (p / "SKILL.md").is_file()
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="find-skills",
        description="Search GitHub for popular agent skills.",
    )
    parser.add_argument("query", nargs="?", help='e.g. "pdf skill" or "claude skills"')
    parser.add_argument("--min-stars", type=int, default=0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--installed", choices=list(AGENT_FOLDERS), help="list installed skills for this agent")
    args = parser.parse_args(argv)

    if args.installed:
        for name in list_installed(args.installed):
            print(name)
        return 0
    if not args.query:
        parser.print_usage(sys.stderr)
        return 1
    token = os.environ.get("GITHUB_TOKEN")
    try:
        results = find_skills(args.query, token=token, min_stars=args.min_stars, limit=args.limit)
    except RuntimeError as exc:
        print(f"find-skills: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            print(f"{result['stars']:>7}  {result['full_name']}  {result['url']}")
            if result["description"]:
                print(f"         {result['description']}")
            print(f"         license: {result['license']}  updated: {result['updated']}")
        print(f"{len(results)} result(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
