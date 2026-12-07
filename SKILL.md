---
name: skill-discovery
description: Find the agent skill a job actually needs, from the popular ones people already use, and install it safely. Searches GitHub by stars, lists what is already installed, and installs a chosen skill into the right agent folder after checking its SKILL.md. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when someone asks "is there a skill for this", before writing a new skill from scratch, or when setting up a new machine.
---

# Skill discovery

The ecosystem now has tens of thousands of skills. Most jobs already
have one -- the work is finding the good one, not writing another.
This skill finds it and installs it.

## When to use it

- Someone asks "is there a skill for this?"
- Before writing a new skill from scratch -- check first.
- Setting up a new machine or a new agent.
- A task keeps coming up and you suspect a skill already covers it.

## How it works

Start from the job, not from the leaderboard. The most-starred skill
is not the right one if it solves a different job.

### 1. Name the job in one sentence

"I need to work with PDF files", "I need to review a repo", "I need
to turn notes into a quiz". One job, one sentence. If the job needs
two sentences, it is two jobs -- search twice.

### 2. Search the popular sources

```bash
python scripts/find_skills.py "pdf skill" --limit 10
python scripts/find_skills.py "claude skills" --min-stars 1000
```

The search uses the GitHub repository search API, ranked by stars.
Set `GITHUB_TOKEN` in the environment for the higher rate limit
(60 requests/hour unauthenticated). Also check the directories
people actually browse:

- skills.sh -- install counts, the closest thing to usage numbers
- Stackscape trending -- daily star movement
- Anthropic's official skills repo (`anthropics/skills`) -- the
  document skills (pdf, docx, xlsx, pptx), frontend-design,
  skill-creator, webapp-testing
- GitHub's Awesome Copilot collection -- test-gap-audit,
  bug-reproduction-brief, planning-with-files

### 3. Shortlist three, with numbers

For each candidate write one line: stars, license, last update, and
what job it covers. Prefer a skill that does the one job well over
a pack that does ten jobs vaguely. Drop anything whose last update
is over a year old unless nothing newer exists.

### 4. Read before installing

Stars are a popularity signal, not a safety signal. A skill is
instructions your agent follows, and some include scripts that run
on your machine. Before installing, read:

- the skill's `SKILL.md` -- what it does and what it will run
- its `scripts/` -- what the code actually does
- its README -- install steps and caveats

If a skill asks for credentials, network access, or file writes
beyond the job, say so before installing it.

### 5. Install

```bash
python scripts/install_skill.py https://github.com/owner/repo.git skills/pdf --agent claude
```

The installer clones shallowly, checks the skill folder has a
`SKILL.md` with a name and description in its frontmatter, and
copies it into the agent's skills folder. It never executes the
skill's scripts. `--dry-run` validates without installing;
`--force` replaces an existing install.

### 6. Verify it landed

```bash
python scripts/find_skills.py --installed claude
```

The skill should appear in the list. Then use it once on a real
task -- an install that is never invoked is not a discovery, it is
clutter. If it does not help, remove it.

## Rules

- Never install a skill you have not read. Stars, install counts,
  and recommendations are not a substitute for reading `SKILL.md`.
- Never claim a skill is safe because it is popular. Say what you
  checked and what you did not.
- Never install two skills for the same job. Pick one, try it, and
  only replace it when it fails on a real task.
- Do not install a skill pack just because it is big. Install the
  one skill the job needs.
- If no good skill exists, say so -- that is when writing a new
  skill is the right answer, not a failure.

## Scripts

- `scripts/find_skills.py` -- GitHub search by stars
  (`--min-stars`, `--limit`, `--format json`), `--installed` lists
  installed skills. Exit `0`/`1`/`2`. Needs no token for light use;
  `GITHUB_TOKEN` raises the rate limit.
- `scripts/install_skill.py` -- shallow-clone, validate frontmatter,
  copy into `~/.claude/skills`, `~/.codex/skills`, or
  `~/.gemini/skills`. `--dry-run`, `--force`, `--dest`. Exit
  `0`/`1`/`2`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus two standalone scripts, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/skill-discovery/`
- **Codex:** copy it to `~/.codex/skills/skill-discovery/`
- **Gemini CLI:** copy it to `~/.gemini/skills/skill-discovery/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the scripts in a terminal.
