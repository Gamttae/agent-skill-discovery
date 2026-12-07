"""Tests for install-skill: frontmatter validation and installs."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from install_skill import (  # noqa: E402
    install_from_dir,
    install_from_url,
    main,
    read_frontmatter,
    validate_skill_dir,
)

GOOD_SKILL = """---
name: pdf
description: Work with PDF files
---

# PDF skill
"""

NO_FRONTMATTER = "# No frontmatter here\n"

NO_NAME = """---
description: Missing a name
---

# Skill
"""

NO_DESCRIPTION = """---
name: pdf
---

# Skill
"""


def write_skill(tmp_path, content=GOOD_SKILL, name="pdf"):
    skill = tmp_path / name
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text(content)
    return skill


def test_read_frontmatter_parses_name_and_description(tmp_path):
    fields = read_frontmatter(write_skill(tmp_path))
    assert fields["name"] == "pdf"
    assert fields["description"] == "Work with PDF files"


def test_read_frontmatter_missing_file(tmp_path):
    assert read_frontmatter(tmp_path / "nope") is None


def test_read_frontmatter_no_frontmatter(tmp_path):
    assert read_frontmatter(write_skill(tmp_path, NO_FRONTMATTER)) is None


def test_validate_good_skill(tmp_path):
    ok, name = validate_skill_dir(write_skill(tmp_path))
    assert ok is True
    assert name == "pdf"


def test_validate_missing_name(tmp_path):
    ok, reason = validate_skill_dir(write_skill(tmp_path, NO_NAME))
    assert ok is False
    assert "name" in reason


def test_validate_missing_description(tmp_path):
    ok, reason = validate_skill_dir(write_skill(tmp_path, NO_DESCRIPTION))
    assert ok is False
    assert "description" in reason


def test_validate_missing_skill_md(tmp_path):
    ok, reason = validate_skill_dir(tmp_path)
    assert ok is False
    assert "SKILL.md" in reason


def test_install_from_dir_copies_files(tmp_path):
    src = write_skill(tmp_path / "src")
    (src / "scripts").mkdir()
    (src / "scripts" / "tool.py").write_text("print('hi')\n")
    dest_root = tmp_path / "dest"
    ok, dest = install_from_dir(src, dest_root)
    assert ok is True
    assert (Path(dest) / "SKILL.md").is_file()
    assert (Path(dest) / "scripts" / "tool.py").is_file()


def test_install_from_dir_refuses_existing(tmp_path):
    src = write_skill(tmp_path / "src")
    dest_root = tmp_path / "dest"
    assert install_from_dir(src, dest_root)[0] is True
    ok, reason = install_from_dir(src, dest_root)
    assert ok is False
    assert "already installed" in reason


def test_install_from_dir_force_replaces(tmp_path):
    src = write_skill(tmp_path / "src")
    dest_root = tmp_path / "dest"
    assert install_from_dir(src, dest_root)[0] is True
    (dest_root / "pdf" / "stale.txt").write_text("stale")
    ok, _ = install_from_dir(src, dest_root, force=True)
    assert ok is True
    assert not (dest_root / "pdf" / "stale.txt").exists()


def make_git_repo(tmp_path, skill_content=GOOD_SKILL):
    repo = tmp_path / "repo"
    skill = repo / "skills" / "pdf"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(skill_content)
    env = {
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True, env=env)
    return repo


def test_install_from_url_clones_local_repo(tmp_path):
    repo = make_git_repo(tmp_path)
    dest_root = tmp_path / "dest"
    ok, dest = install_from_url(str(repo), "skills/pdf", dest_root)
    assert ok is True
    assert (Path(dest) / "SKILL.md").is_file()


def test_install_from_url_bad_repo(tmp_path):
    ok, reason = install_from_url(str(tmp_path / "no-such-repo"), "skills/pdf", tmp_path / "dest")
    assert ok is False
    assert "clone failed" in reason


def test_install_from_url_invalid_skill(tmp_path):
    repo = make_git_repo(tmp_path, skill_content=NO_FRONTMATTER)
    ok, reason = install_from_url(str(repo), "skills/pdf", tmp_path / "dest")
    assert ok is False
    assert "SKILL.md" in reason


def test_cli_dry_run_validates(tmp_path, capsys):
    repo = make_git_repo(tmp_path)
    code = main([str(repo), "skills/pdf", "--dest", str(tmp_path / "dest"), "--dry-run"])
    assert code == 0
    assert capsys.readouterr().out.strip() == "valid"
    assert not (tmp_path / "dest").exists()


def test_cli_install_writes_to_dest(tmp_path, capsys):
    repo = make_git_repo(tmp_path)
    code = main([str(repo), "skills/pdf", "--dest", str(tmp_path / "dest")])
    assert code == 0
    assert (tmp_path / "dest" / "pdf" / "SKILL.md").is_file()
    assert "installed to" in capsys.readouterr().out
