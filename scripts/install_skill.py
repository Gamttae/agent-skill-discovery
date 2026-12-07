"""Install an agent skill from a GitHub repo into an agent's skills folder.

Clones the repo shallowly, checks the skill folder has a SKILL.md with
a name and description in its frontmatter, and copies it into
~/.claude/skills (or the Codex / Gemini CLI equivalent). It never
executes the skill's scripts -- reading them first is the installer's
job, not this tool's.

Exit codes: 0 = installed, 1 = usage error, 2 = install failure.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

AGENT_FOLDERS = {
    "claude": ".claude/skills",
    "codex": ".codex/skills",
    "gemini": ".gemini/skills",
}

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def read_frontmatter(skill_dir: pathlib.Path) -> dict | None:
    """Parse the YAML frontmatter of SKILL.md; None when it is missing."""
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        return None
    match = FRONTMATTER_RE.match(path.read_text(errors="ignore"))
    if not match:
        return None
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def validate_skill_dir(skill_dir: pathlib.Path) -> tuple[bool, str]:
    """A skill is valid when SKILL.md exists with a name and description."""
    fields = read_frontmatter(skill_dir)
    if fields is None:
        return False, "no SKILL.md with YAML frontmatter"
    if not fields.get("name"):
        return False, "SKILL.md frontmatter has no name"
    if not fields.get("description"):
        return False, "SKILL.md frontmatter has no description"
    return True, fields["name"]


def install_from_dir(src: pathlib.Path, dest_root: pathlib.Path, force: bool = False) -> tuple[bool, str]:
    valid, info = validate_skill_dir(src)
    if not valid:
        return False, info
    dest = dest_root / info
    if dest.exists() and not force:
        return False, f"already installed at {dest} (use --force to replace)"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    return True, str(dest)


def install_from_url(repo_url: str, skill_path: str, dest_root: pathlib.Path, force: bool = False) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="skill-install-") as tmp:
        clone = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, tmp + "/repo"],
            capture_output=True,
            text=True,
        )
        if clone.returncode != 0:
            return False, f"git clone failed: {clone.stderr.strip().splitlines()[-1] if clone.stderr.strip() else 'unknown error'}"
        return install_from_dir(pathlib.Path(tmp) / "repo" / skill_path, dest_root, force=force)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="install-skill",
        description="Install an agent skill from a GitHub repo.",
    )
    parser.add_argument("repo_url", help="e.g. https://github.com/owner/repo.git")
    parser.add_argument("skill_path", help="folder inside the repo, e.g. skills/pdf")
    parser.add_argument("--agent", choices=list(AGENT_FOLDERS), default="claude")
    parser.add_argument("--dest", help="override the skills folder")
    parser.add_argument("--force", action="store_true", help="replace an existing install")
    parser.add_argument("--dry-run", action="store_true", help="validate only, install nothing")
    args = parser.parse_args(argv)

    dest_root = pathlib.Path(args.dest) if args.dest else pathlib.Path.home() / AGENT_FOLDERS[args.agent]
    if args.dry_run:
        with tempfile.TemporaryDirectory(prefix="skill-install-") as tmp:
            clone = subprocess.run(
                ["git", "clone", "--depth", "1", args.repo_url, tmp + "/repo"],
                capture_output=True,
                text=True,
            )
            if clone.returncode != 0:
                print("install-skill: git clone failed", file=sys.stderr)
                return 2
            valid, info = validate_skill_dir(pathlib.Path(tmp) / "repo" / args.skill_path)
        print("valid" if valid else f"invalid: {info}")
        return 0 if valid else 2

    ok, info = install_from_url(args.repo_url, args.skill_path, dest_root, force=args.force)
    if ok:
        print(f"installed to {info}")
        print("Read the skill's SKILL.md and any scripts before using it.")
        return 0
    print(f"install-skill: {info}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
