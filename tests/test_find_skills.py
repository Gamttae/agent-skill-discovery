"""Tests for find-skills: parsing, ranking, installed listing."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import find_skills as find_skills_mod  # noqa: E402
from find_skills import find_skills, list_installed, main, parse_results  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

SAMPLE_PAYLOAD = {
    "total_count": 3,
    "items": [
        {
            "name": "skills",
            "full_name": "alpha/skills",
            "stargazers_count": 100,
            "description": "A skill pack",
            "html_url": "https://github.com/alpha/skills",
            "license": {"spdx_id": "MIT"},
            "updated_at": "2026-12-01T00:00:00Z",
        },
        {
            "name": "skills",
            "full_name": "beta/skills",
            "stargazers_count": 500,
            "description": None,
            "html_url": "https://github.com/beta/skills",
            "license": None,
            "updated_at": "2026-11-20T00:00:00Z",
        },
        {
            "name": "skills",
            "full_name": "alpha/skills",
            "stargazers_count": 100,
            "description": "duplicate",
            "html_url": "https://github.com/alpha/skills",
            "license": {"spdx_id": "MIT"},
            "updated_at": "2026-12-01T00:00:00Z",
        },
    ],
}


def test_parse_results_sorts_by_stars_desc():
    results = parse_results(SAMPLE_PAYLOAD)
    assert [r["full_name"] for r in results] == ["beta/skills", "alpha/skills"]


def test_parse_results_dedupes_by_full_name():
    assert len(parse_results(SAMPLE_PAYLOAD)) == 2


def test_parse_results_handles_missing_fields():
    beta = parse_results(SAMPLE_PAYLOAD)[0]
    assert beta["description"] == ""
    assert beta["license"] == "unknown"
    assert beta["updated"] == "2026-11-20"


def test_parse_results_empty_payload():
    assert parse_results({}) == []
    assert parse_results({"items": []}) == []


def test_find_skills_applies_min_stars(monkeypatch):
    monkeypatch.setattr(find_skills_mod, "search_github", lambda *a, **k: SAMPLE_PAYLOAD)
    assert [r["full_name"] for r in find_skills("skills", min_stars=200)] == ["beta/skills"]


def test_find_skills_applies_limit(monkeypatch):
    monkeypatch.setattr(find_skills_mod, "search_github", lambda *a, **k: SAMPLE_PAYLOAD)
    assert len(find_skills("skills", limit=1)) == 1


def test_find_skills_raises_on_api_error(monkeypatch):
    import pytest

    monkeypatch.setattr(find_skills_mod, "search_github", lambda *a, **k: {"error": "boom", "items": []})
    with pytest.raises(RuntimeError, match="boom"):
        find_skills("skills")


def test_list_installed_reads_skill_folders(tmp_path):
    root = tmp_path / ".claude" / "skills"
    (root / "pdf").mkdir(parents=True)
    (root / "pdf" / "SKILL.md").write_text("---\nname: pdf\n---\n")
    (root / "empty").mkdir()
    assert list_installed("claude", home=tmp_path) == ["pdf"]


def test_list_installed_missing_folder(tmp_path):
    assert list_installed("codex", home=tmp_path) == []


def test_list_installed_unknown_agent_raises():
    import pytest

    with pytest.raises(KeyError):
        list_installed("cursor", home=Path("/tmp"))


def test_cli_installed_lists_names(tmp_path, capsys):
    root = tmp_path / ".claude" / "skills"
    (root / "pdf").mkdir(parents=True)
    (root / "pdf" / "SKILL.md").write_text("---\nname: pdf\n---\n")
    import os

    monkeypatch_home = tmp_path
    old_home = os.environ.get("HOME")
    os.environ["HOME"] = str(monkeypatch_home)
    try:
        assert main(["--installed", "claude"]) == 0
    finally:
        if old_home is None:
            del os.environ["HOME"]
        else:
            os.environ["HOME"] = old_home
    assert capsys.readouterr().out.strip() == "pdf"


def test_cli_missing_query_exits_one():
    assert main([]) == 1


def test_cli_json_output(monkeypatch, capsys):
    monkeypatch.setattr(find_skills_mod, "search_github", lambda *a, **k: SAMPLE_PAYLOAD)
    assert main(["skills", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["full_name"] == "beta/skills"


def test_cli_api_error_exits_two(monkeypatch):
    monkeypatch.setattr(find_skills_mod, "search_github", lambda *a, **k: {"error": "rate limited", "items": []})
    assert main(["skills"]) == 2
