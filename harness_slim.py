#!/usr/bin/env python3
"""harness-slim: find token-wasting lines in agent rule files.

Tool-agnostic: scans AGENTS.md, CLAUDE.md, GEMINI.md, SKILL.md, Copilot,
Cursor, Windsurf, Cline, Roo, Kilo Code, Continue, Kiro and other instruction files and
rules folders, and reports each finding with its file, line number, a rule
code and an estimated token cost. Python 3.8+, standard library only.

    python3 harness_slim.py [paths ...] [--json] [--max-tokens N] [--fail-on LEVEL]
"""
import argparse
import json
import math
import os
import re
import sys

VERSION = "1.0.0"

RULE_NAMES = {
    # Cross-agent standards
    "AGENTS.md", "AGENT.md", "SKILL.md",
    # Tool-specific instruction files
    "CLAUDE.md", "GEMINI.md", "QWEN.md", "CONVENTIONS.md",
    "copilot-instructions.md", ".goosehints",
    ".cursorrules", ".windsurfrules", ".clinerules",
}
RULE_DIRS = (
    ".cursor/rules", ".claude/rules", ".windsurf/rules", ".clinerules", ".github/instructions",
    ".roo/rules", ".continue/rules", ".kilocode/rules", ".kiro/steering", ".trae/rules",
    ".agents/rules", ".opencode/rules", ".augment/rules",
)
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "target", "vendor",
             "__pycache__", ".next", "site-packages", ".tox", "coverage"}
TEXT_EXT = {".md", ".mdc", ".txt", ".markdown"}

# code, level, label, regex, fix hint
PATTERNS = [
    ("HS101", "warn", "booster", re.compile(
        r"(?:\b(?:CRITICAL|IMPORTANT|WARNING|ATTENTION)\b[:!]?|\b(?:MUST(?: NOT)?|NEVER|ALWAYS|REQUIRED|MANDATORY)\b(?=[:!]))"
        r"|\b(very important|extremely important|under no circumstances|it is imperative|absolutely (?:must|never)|make sure to always)\b"),
     "Say the rule once in plain words; capitals and alarms rarely change behaviour on current models."),
    ("HS102", "warn", "reasoning scaffold", re.compile(
        r"\b(think (?:about (?:this|it) )?step[ -]by[ -]step|let'?s think|take a deep breath|chain[ -]of[ -]thought"
        r"|show (?:your|all) (?:reasoning|thinking|work)|explain your reasoning (?:before|first)|reason (?:carefully )?before (?:you )?(?:answer|act))",
        re.I),
     "Drop forced reasoning steps unless a check shows they help on your tasks."),
    ("HS103", "warn", "role-play opener", re.compile(
        r"\b(you are an? (?:world[- ]class|expert|senior|experienced|highly skilled|professional|brilliant|seasoned)"
        r"|act as an? (?:expert|senior|world[- ]class|professional)|as an? expert)", re.I),
     "Remove the persona; state the task and the standard directly."),
    ("HS104", "info", "forced verification", re.compile(
        r"\b(double[- ]check|triple[- ]check|verify (?:twice|again|everything|your (?:work|answer|output)) (?:before|after)?"
        r"|re-?verify|check (?:your|the) (?:work|answer|output) (?:again|twice)|always (?:verify|validate)\b)",
        re.I),
     "Keep one check tied to a real command or test; drop repeated 'verify again' loops."),
    ("HS105", "info", "forced delegation", re.compile(
        r"\b(always (?:use|spawn|launch|delegate to|call) (?:a |an )?(?:sub-?agents?|reviewer|review agent|second model|critic)"
        r"|(?:have|ask) (?:a |an )?(?:reviewer|second model|critic) (?:model )?(?:review|check))",
        re.I),
     "Let the agent decide when to delegate; forced sub-agents and reviewers add cost."),
    ("HS106", "info", "filler", re.compile(
        r"\b(please note that|it is worth noting|keep in mind that|as an ai|remember to always|needless to say|in order to)\b",
        re.I),
     "Cut the filler phrase; keep the instruction."),
]

LEVELS = {"info": 1, "warn": 2}


def est_tokens(text):
    return int(math.ceil(len(text) / 4.0))


def is_rule_file(path, root):
    name = os.path.basename(path)
    if name in RULE_NAMES:
        return True
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    ext = os.path.splitext(name)[1].lower()
    in_rules_dir = any(("/" + d + "/") in ("/" + rel) for d in RULE_DIRS)
    if in_rules_dir and (ext in TEXT_EXT or ext == ""):
        return True
    if name == "SKILL.md" or rel.endswith("/SKILL.md"):
        return True
    return False


def collect(paths):
    files = []
    missing = []
    for p in paths:
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
                for fn in sorted(filenames):
                    full = os.path.join(dirpath, fn)
                    if is_rule_file(full, p):
                        files.append(full)
        else:
            missing.append(p)
    seen, out = set(), []
    for f in files:
        key = os.path.realpath(f)
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out, missing


def norm(line):
    s = line.strip().lower()
    s = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", s)
    s = re.sub(r"[*_`]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.rstrip(".")


def scan_text(text, max_tokens=2000):
    findings = []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    in_fence = False
    in_front = bool(lines) and lines[0].strip() == "---"
    seen = {}
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if in_front:
            if i > 1 and stripped == "---":
                in_front = False
            continue
        if re.match(r"^(```|~~~)", stripped):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        # ignore inline code spans, which often quote commands or flags
        prose = re.sub(r"`[^`]*`", "", line)
        for code, level, label, rx, fix in PATTERNS:
            for m in rx.finditer(prose):
                hit = m.group(0)
                findings.append({"line": i, "code": code, "level": level, "rule": label,
                                 "match": hit.strip(), "tokens": max(1, est_tokens(hit)), "fix": fix})
        key = norm(line)
        if len(key) >= 20 and not stripped.startswith("|---") and not set(stripped) <= set("|-: "):
            if key in seen:
                findings.append({"line": i, "code": "HS107", "level": "warn", "rule": "duplicate line",
                                 "match": stripped[:60], "tokens": est_tokens(stripped),
                                 "fix": "Same instruction as line %d; keep one." % seen[key]})
            else:
                seen[key] = i
    total = est_tokens(text)
    if total > max_tokens:
        findings.append({"line": 1, "code": "HS108", "level": "warn", "rule": "oversized file",
                         "match": "~%d tokens" % total, "tokens": total - max_tokens,
                         "fix": "Over %d tokens; move rare, task-specific detail into files loaded on demand." % max_tokens})
    findings.sort(key=lambda f: (f["line"], f["code"]))
    return findings, total


def read_text(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    if b"\x00" in raw[:4096]:
        raise ValueError("binary file")
    return raw.decode("utf-8-sig", errors="replace")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="harness-slim", description="Find token-wasting lines in agent rule files.")
    ap.add_argument("paths", nargs="*", default=["."], help="files or folders (default: current folder)")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON")
    ap.add_argument("--max-tokens", type=int, default=2000, help="flag rule files above this estimated size (default 2000)")
    ap.add_argument("--fail-on", choices=["none", "info", "warn"], default="warn",
                    help="exit 1 when a finding of this level or higher exists (default warn)")
    ap.add_argument("--version", action="version", version="harness-slim " + VERSION)
    args = ap.parse_args(argv)
    paths = args.paths or ["."]
    files, missing = collect(paths)
    report = []
    errors = [{"path": p, "error": "not found"} for p in missing]
    for f in files:
        try:
            text = read_text(f)
        except (OSError, ValueError) as e:
            errors.append({"path": f, "error": str(e)})
            continue
        findings, total = scan_text(text, args.max_tokens)
        report.append({"path": f, "tokens": total, "findings": findings})

    all_f = [x for r in report for x in r["findings"]]
    summary = {
        "files": len(report),
        "tokens": sum(r["tokens"] for r in report),
        "findings": len(all_f),
        "flagged_tokens": sum(x["tokens"] for x in all_f if x["code"] != "HS108"),
        "errors": len(errors),
    }
    if args.json:
        print(json.dumps({"version": VERSION, "summary": summary, "results": report, "errors": errors}, indent=2))
    else:
        for r in report:
            for x in r["findings"]:
                print("%s:%d: %s %s: %s [%s] (~%d tokens)" % (
                    r["path"], x["line"], x["code"], x["level"], x["rule"], x["match"], x["tokens"]))
                print("    fix: " + x["fix"])
        for e in errors:
            print("%s: error: %s" % (e["path"], e["error"]), file=sys.stderr)
        if not report and not errors:
            print("No rule files found. Pass a file, or a folder containing AGENTS.md, CLAUDE.md, SKILL.md or a rules folder.")
        print("Scanned %d file(s), ~%d tokens; %d finding(s), ~%d tokens in flagged phrases." % (
            summary["files"], summary["tokens"], summary["findings"], summary["flagged_tokens"]))
        print("Token counts are estimates (characters / 4).")
    if errors:
        return 2
    if args.fail_on != "none":
        threshold = LEVELS[args.fail_on]
        if any(LEVELS[x["level"]] >= threshold for x in all_f):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
