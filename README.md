# agent-skill-discovery

A portable agent skill for finding the skill a job actually needs --
from the popular ones people already use -- and installing it safely.
It searches GitHub by stars, lists what is already installed, and
installs a chosen skill into the right agent folder after checking
its `SKILL.md`. It works in Claude Code, Codex, and Gemini CLI as a
skill, and in ChatGPT or Gemini chat as a pasted playbook.

The ecosystem now has tens of thousands of skills. Most jobs already
have one -- the work is finding the good one, not writing another.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-discovery.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/skill-discovery` |
| Codex | `~/.codex/skills/skill-discovery` |
| Gemini CLI | `~/.gemini/skills/skill-discovery` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tools.

## Use the scripts directly

No Claude needed — the scripts are plain Python 3.9+, zero dependencies.

```bash
python scripts/find_skills.py "pdf skill" --limit 10
python scripts/find_skills.py "claude skills" --min-stars 1000
python scripts/find_skills.py --installed claude
python scripts/install_skill.py https://github.com/owner/repo.git skills/pdf --agent claude
```

`find-skills` ranks GitHub results by stars. Set `GITHUB_TOKEN` for
the higher rate limit (60 requests/hour unauthenticated).
`install-skill` clones shallowly, validates the skill's frontmatter,
and copies it into the agent's skills folder. It never executes the
skill's scripts — reading them first is your job.

## The rule this skill is built on

Stars are a popularity signal, not a safety signal. A skill is
instructions your agent follows, and some include scripts that run
on your machine. Always read a skill's `SKILL.md` and its scripts
before installing it.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 29 tests
```

## License

MIT
