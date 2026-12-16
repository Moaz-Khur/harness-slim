---
name: harness-slim
description: For any AI coding agent or chat AI. Finds and removes token-wasting lines in agent rule files (AGENTS.md, CLAUDE.md, GEMINI.md, SKILL.md, Copilot, Cursor, Windsurf, Cline and others). Runs the bundled linter when a shell is available, then proposes a slimmer version that keeps every real requirement.
---

# Harness Slim

**Find the lines in agent rule files that spend tokens without improving results, and slim them without losing a requirement. For every AI tool.**

## When to use

- The user asks to audit, slim, trim, clean up or shorten rule or instruction files.
- The user asks why an agent ignores its rules or uses too many tokens on setup.
- Otherwise do not scan anything; answer normally.

## Steps

1. **Find the files.** Look for every instruction file the project uses: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md` (including `skills/**/SKILL.md`), `.github/copilot-instructions.md`, `.cursorrules`, `.windsurfrules`, `.clinerules`, `CONVENTIONS.md`, and rules folders such as `.cursor/rules/`, `.windsurf/rules/`, `.clinerules/`, `.roo/rules/` and `.github/instructions/`. Only read files inside the current project unless the user names another path.
2. **Lint.** If a shell is available, run `python3 harness_slim.py .` from the project root (or `python3 harness_slim.py <file>`). Add `--json` for machine-readable output. If the script is not present, apply the checks below by hand and give line numbers.
3. **Review each finding.** A finding is a hint, not a verdict. Keep a line if it states a real project requirement, a command, a path or a safety limit.
4. **Propose the slimmer file** in a code block or as a diff. Keep every requirement, command, path and constraint. Change wording only where a finding justifies it.
5. **Report** what was removed or rewritten, line by line, with the estimated tokens saved. Do not edit files unless the user asks.

## What to flag

| Code | Pattern | Slimmer form |
|---|---|---|
| HS101 | Shouted boosters such as all-caps alarms, `"very important"`, `"under no circumstances"` | The rule once, in plain words |
| HS102 | Forced reasoning steps such as `"think step by step"` or `"show your reasoning"` | Remove, unless a check shows it helps |
| HS103 | Role-play openers such as `"You are a world-class expert"` | The task and the standard, directly |
| HS104 | Repeated verification loops such as `"double-check"` or `"verify again"` | One check tied to a real command or test |
| HS105 | Forced delegation such as `"always spawn a reviewer"` | Let the agent decide when to delegate |
| HS106 | Filler such as `"please note that"`, `"keep in mind that"`, `"in order to"` | The instruction alone |
| HS107 | The same instruction written twice | Keep one |
| HS108 | A rule file far larger than it needs to be | Move rare detail into files loaded on demand |

## Rules

- Never drop a requirement, command, file path, version or safety limit to save tokens.
- Do not invent findings, line numbers or token counts. Token counts are estimates (characters divided by 4).
- Leave code blocks and examples alone.
- Prefer cutting whole lines over rewording lines that are already clear.

## Short version

For custom-instruction boxes. Paste this block on its own:

```
Harness Slim: When I ask you to audit, slim or shorten agent rule files (AGENTS.md, CLAUDE.md, GEMINI.md, SKILL.md, Copilot, Cursor, Windsurf, Cline and other rules files), list each token-wasting line with its line number: shouted boosters and all-caps alarms, forced "step by step" reasoning, role-play openers, repeated "double-check" loops, forced reviewer or sub-agent steps, filler phrases, duplicated instructions, and oversized files. Then propose a slimmer version that keeps every requirement, command, path and safety limit, and report what changed and the estimated tokens saved (characters / 4). Do not edit files unless I ask. If I do not ask for an audit, answer normally.
```
