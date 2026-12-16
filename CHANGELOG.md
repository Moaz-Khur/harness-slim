# Changelog

## 1.0.0 - 2026-12-16

- First release.
- `harness_slim.py`: a zero-dependency linter for agent rule files with 8 rules, line numbers, estimated token costs, JSON output and CI-friendly exit codes.
- `tests/`: 22 unit tests covering each rule, code blocks, front matter, CRLF, BOM, binary and missing files, and exit codes.
- `SKILL.md` reviews the findings and proposes a slimmer file that keeps every requirement.
- Copies for `AGENTS.md`, editor rules and plugin installs, kept in sync by `.github/check.py`.
- `install.sh`: installs into always-on rule files, in one project or, with `--global`, for every session.
- `examples/`: a bloated rule file and a slimmed version.
- Logo and icon in `assets/`.
- Tool-agnostic by default: the linter also finds `AGENT.md`, `QWEN.md`, `CONVENTIONS.md`, `.goosehints`, and rules in `.roo/rules/`, `.kilocode/rules/`, `.continue/rules/`, `.kiro/steering/`, `.trae/rules/`, `.agents/rules/`, `.opencode/rules/`, `.augment/rules/` and `.claude/rules/`, including extensionless Cline rule files.
- `install.sh` adds `--copilot`, `--windsurf`, `--cline`, `--roo` and `--opencode`, and leaves existing copies unchanged.
- README, SKILL.md and plugin descriptions say it works with any AI coding agent or chat AI.
