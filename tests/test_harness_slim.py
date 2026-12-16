import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import harness_slim as hs  # noqa: E402


def codes(text, **kw):
    findings, _ = hs.scan_text(text, **kw)
    return [(f["line"], f["code"]) for f in findings]


class ScanTests(unittest.TestCase):
    def test_each_rule(self):
        cases = {
            "HS101": "CRITICAL: read this first.\n",
            "HS102": "Think step by step before you answer.\n",
            "HS103": "You are a world-class engineer.\n",
            "HS104": "Double-check the result.\n",
            "HS105": "Always spawn a reviewer subagent.\n",
            "HS106": "Please note that tests use pytest.\n",
        }
        for code, text in cases.items():
            with self.subTest(code=code):
                self.assertIn((1, code), codes(text))

    def test_plain_rules_are_clean(self):
        text = (
            "# Rules\n\n- Run `npm test` before you finish.\n"
            "- You must keep changes small.\n- Never commit secrets.\n"
            "- Always use the existing formatter.\n"
        )
        self.assertEqual(codes(text), [])

    def test_must_only_when_emphasised(self):
        self.assertEqual(codes("You MUST run tests.\n"), [])
        self.assertIn((1, "HS101"), codes("MUST: run tests.\n"))
        self.assertIn((1, "HS101"), codes("NEVER! edit generated files.\n"))

    def test_line_numbers(self):
        text = "one\ntwo\n\nThink step by step.\n"
        self.assertEqual(codes(text), [(4, "HS102")])

    def test_code_fences_and_inline_code_skipped(self):
        text = "```\nCRITICAL: think step by step\n```\nUse `Double-check` as a label.\n"
        self.assertEqual(codes(text), [])
        tilde = "~~~md\nYou are a world-class expert\n~~~\n"
        self.assertEqual(codes(tilde), [])

    def test_frontmatter_skipped_but_lines_counted(self):
        text = "---\ndescription: CRITICAL: x\nalwaysApply: true\n---\nThink step by step.\n"
        self.assertEqual(codes(text), [(5, "HS102")])

    def test_duplicate_lines(self):
        text = "- Run the tests before you finish.\n* run the tests before you finish\n"
        found, _ = hs.scan_text(text)
        self.assertEqual([(f["line"], f["code"]) for f in found], [(2, "HS107")])
        self.assertIn("line 1", found[0]["fix"])

    def test_short_lines_and_tables_not_duplicates(self):
        text = "- ok\n- ok\n|---|---|\n|---|---|\n"
        self.assertEqual(codes(text), [])

    def test_crlf(self):
        self.assertEqual(codes("a\r\nThink step by step.\r\n"), [(2, "HS102")])

    def test_oversized(self):
        text = "word " * 2000
        self.assertIn((1, "HS108"), codes(text, max_tokens=100))
        self.assertNotIn((1, "HS108"), codes(text, max_tokens=100000))

    def test_empty(self):
        self.assertEqual(codes(""), [])

    def test_token_estimate(self):
        self.assertEqual(hs.est_tokens(""), 0)
        self.assertEqual(hs.est_tokens("abcd"), 1)
        self.assertEqual(hs.est_tokens("abcde"), 2)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text, mode="w"):
        path = os.path.join(self.d, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if "b" in mode:
            with open(path, mode) as f:
                f.write(text)
        else:
            with open(path, mode, encoding="utf-8") as f:
                f.write(text)
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = hs.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_discovers_rule_files_only(self):
        self.write("AGENTS.md", "ok\n")
        self.write("CLAUDE.md", "ok\n")
        self.write(".cursor/rules/a.mdc", "ok\n")
        self.write("skills/x/SKILL.md", "ok\n")
        self.write(".github/copilot-instructions.md", "ok\n")
        self.write("README.md", "CRITICAL: not a rule file\n")
        self.write("node_modules/pkg/AGENTS.md", "CRITICAL: skipped\n")
        self.write(".cursor/rules/logo.png", b"\x89PNG\x00\x00", mode="wb")
        code, out, err = self.run_cli(self.d, "--json")
        data = json.loads(out)
        names = sorted(os.path.relpath(r["path"], self.d).replace(os.sep, "/") for r in data["results"])
        self.assertEqual(names, [".cursor/rules/a.mdc", ".github/copilot-instructions.md",
                                 "AGENTS.md", "CLAUDE.md", "skills/x/SKILL.md"])
        self.assertEqual(code, 0)
        self.assertEqual(data["summary"]["findings"], 0)

    def test_discovers_rule_files_of_every_tool(self):
        wanted = [
            "AGENTS.md", "AGENT.md", "CLAUDE.md", "GEMINI.md", "QWEN.md", "CONVENTIONS.md", ".goosehints",
            ".github/copilot-instructions.md", ".github/instructions/py.instructions.md",
            ".cursorrules", ".cursor/rules/a.mdc", ".claude/rules/b.md",
            ".windsurfrules", ".windsurf/rules/w.md", ".clinerules/01-style",
            ".roo/rules/r.md", ".kilocode/rules/k.md", ".continue/rules/c.md", ".kiro/steering/s.md",
            ".trae/rules/t.md", ".agents/rules/g.md", ".opencode/rules/o.md", ".augment/rules/u.md",
            "skills/deep/nested/SKILL.md",
        ]
        for rel in wanted:
            self.write(rel, "ok\n")
        for rel in ["README.md", "docs/guide.md", ".cursor/rules/logo.png", ".roo/rules/image.png"]:
            self.write(rel, "CRITICAL: not a rule file\n")
        code, out, _ = self.run_cli(self.d, "--json")
        names = sorted(os.path.relpath(r["path"], self.d).replace(os.sep, "/") for r in json.loads(out)["results"])
        self.assertEqual(names, sorted(wanted))
        self.assertEqual(code, 0)

    def test_explicit_file_is_scanned_whatever_its_name(self):
        p = self.write("notes.txt", "Think step by step.\n")
        code, out, _ = self.run_cli(p)
        self.assertEqual(code, 1)
        self.assertIn("notes.txt:1: HS102", out)

    def test_info_only_does_not_fail_by_default(self):
        p = self.write("AGENTS.md", "Please note that tests use pytest.\n")
        code, _, _ = self.run_cli(p)
        self.assertEqual(code, 0)
        code, _, _ = self.run_cli(p, "--fail-on", "info")
        self.assertEqual(code, 1)
        p2 = self.write("CLAUDE.md", "CRITICAL: x\n")
        code, _, _ = self.run_cli(p2, "--fail-on", "none")
        self.assertEqual(code, 0)

    def test_missing_path(self):
        code, _, err = self.run_cli(os.path.join(self.d, "nope.md"))
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_binary_explicit_file(self):
        p = self.write("blob.md", b"\x00\x01\x02", mode="wb")
        code, _, err = self.run_cli(p)
        self.assertEqual(code, 2)
        self.assertIn("binary", err)

    def test_bom_and_invalid_utf8(self):
        p = self.write("AGENTS.md", b"\xef\xbb\xbfThink step by step. \xff\n", mode="wb")
        code, out, _ = self.run_cli(p)
        self.assertEqual(code, 1)
        self.assertIn(":1: HS102", out)

    def test_duplicate_paths_counted_once(self):
        p = self.write("AGENTS.md", "ok\n")
        _, out, _ = self.run_cli(p, p, self.d, "--json")
        self.assertEqual(json.loads(out)["summary"]["files"], 1)

    def test_no_rule_files(self):
        code, out, _ = self.run_cli(self.d)
        self.assertEqual(code, 0)
        self.assertIn("No rule files found", out)

    def test_subprocess_version(self):
        run = subprocess.run([sys.executable, os.path.join(ROOT, "harness_slim.py"), "--version"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0)
        self.assertIn("1.0.0", run.stdout)


if __name__ == "__main__":
    unittest.main()
