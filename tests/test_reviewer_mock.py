"""End-to-end reviewer test with a FAKE provider — no real API call.

The canned response is what a good model *should* return for the
vulnerable fixture. The test proves the reviewer pipeline (prompt ->
provider -> parse -> line validation) handles it and surfaces both
planted issues. It does NOT prove a live model would find them.
"""
import os
import unittest

from codereview.inputs import load_file
from codereview.reviewer import Reviewer, parse_model_output

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "vulnerable_sample.py")

# Fixture line numbers (verified with `cat -n`): secret = line 4, SQLi = line 8.
CANNED_RESPONSE = """## Summary
Login code interpolates user input into SQL and ships a hardcoded password.
## Findings
### [Critical] SQL injection — `vulnerable_sample.py:8` (CWE-89)
`username` is interpolated directly into the query string.
**Fix:** Use a parameterized query: conn.execute("SELECT * FROM users WHERE name = ?", (username,)).
### [High] Hardcoded secret — `vulnerable_sample.py:4` (CWE-798)
Production password is in source code.
   \"evidence\": \"DB_PASSWORD =\",
**Fix:** Move it to an env var or secrets manager and rotate it.
## What's good
- Small, readable functions.
## Verdict
Request changes
```json
{"verdict": "Request changes", "summary": "Login code interpolates user input into SQL and ships a hardcoded password.",
 "findings": [
  {"severity": "Critical", "file": "vulnerable_sample.py", "line": 8, "title": "SQL injection",
   "explanation": "username is interpolated directly into the query string.",
   \"evidence\": \"query = f\\"SELECT * FROM users WHERE name = '{username}'\\"\",
   "fix": "Use a parameterized query: conn.execute(\\"SELECT * FROM users WHERE name = ?\\", (username,)).",
   "ref": "CWE-89", "dimension": "Security"},
  {"severity": "High", "file": "vulnerable_sample.py", "line": 4, "title": "Hardcoded secret",
   "explanation": "Production password is in source code.",
   \"evidence\": \"DB_PASSWORD =\",
   "fix": "Move it to an env var or secrets manager and rotate it.",
   "ref": "CWE-798", "dimension": "Security"}],
 "whats_good": ["Small, readable functions."]}
```
"""


class FakeProvider:
    """Stand-in for any real model. Records calls; returns canned text."""

    name = "fake"
    provider_name = "Fake (test)"
    model = "fake-1"

    def __init__(self):
        self.calls = 0

    def required_env_vars(self):
        return []

    def check_config(self):
        return None

    def complete(self, prompt, system="", max_tokens=8192):
        self.calls += 1
        return CANNED_RESPONSE


class TestReviewerWithMock(unittest.TestCase):
    def test_finds_sql_injection_and_hardcoded_secret(self):
        files = [load_file(FIXTURE)]
        result = Reviewer(FakeProvider()).review(files)
        titles = [f.title for f in result.findings]
        self.assertIn("SQL injection", titles)
        self.assertIn("Hardcoded secret", titles)
        self.assertEqual(result.verdict, "Request changes")
        by_title = {f.title: f for f in result.findings}
        self.assertEqual(by_title["SQL injection"].line, 8)
        self.assertEqual(by_title["SQL injection"].ref, "CWE-89")
        self.assertEqual(by_title["Hardcoded secret"].line, 4)
        self.assertEqual(by_title["Hardcoded secret"].ref, "CWE-798")
        # Ranked: Critical first.
        self.assertEqual(result.findings[0].severity, "Critical")

    def test_prompt_only_dry_run_does_not_call_provider(self):
        fake = FakeProvider()
        files = [load_file(FIXTURE)]
        system, prompt = Reviewer(fake).build_prompt_only(files)
        self.assertEqual(fake.calls, 0)
        self.assertIn("vulnerable_sample.py", prompt)
        self.assertIn("DB_PASSWORD", prompt)
        self.assertIn("SECURITY", prompt)

    def test_line_validation_flags_line_past_end_of_file(self):
        # Corrupt the line in BOTH the Markdown heading and the JSON block
        # (the parser prefers JSON, so changing only one would not test validation).
        bad = CANNED_RESPONSE.replace("vulnerable_sample.py:8", "vulnerable_sample.py:999")
        bad = bad.replace('"line": 8', '"line": 999')
        result = parse_model_output(bad)
        files = [load_file(FIXTURE)]  # 17 lines
        from codereview.reviewer import validate_line_numbers
        validated = validate_line_numbers(result, files)
        sqli = next(f for f in validated.findings if f.title == "SQL injection")
        self.assertIsNone(sqli.line)
        self.assertIn("line unverified", sqli.explanation)

    def test_line_validation_flags_line_zero(self):
        # Dogfood Dec 4: only f.line > limit was flagged; a model
        # citing line 0 kept it.
        bad = CANNED_RESPONSE.replace("vulnerable_sample.py:8", "vulnerable_sample.py:0")
        bad = bad.replace('"line": 8', '"line": 0')
        result = parse_model_output(bad)
        files = [load_file(FIXTURE)]
        from codereview.reviewer import validate_line_numbers
        validated = validate_line_numbers(result, files)
        sqli = next(f for f in validated.findings if f.title == "SQL injection")
        self.assertIsNone(sqli.line)
        self.assertIn("line unverified", sqli.explanation)


class _NitProvider:
    """Returns 7 distinct nits with verbatim evidence (distinct refs
    so dedupe does not merge them); the nit cap (5) must drop 2."""

    name = "nitfake"
    provider_name = "Nit fake"
    model = "nit-1"

    def required_env_vars(self):
        return []

    def check_config(self):
        return None

    def complete(self, prompt, system="", max_tokens=8192):
        import json as _json
        findings = [{
            "severity": "Low", "file": "vulnerable_sample.py", "line": 4,
            "title": f"Nit {i}", "explanation": f"nit {i}",
            "fix": "polish it", "ref": f"core.style.nit-{i}",
            "dimension": "Maintainability", "evidence": "DB_PASSWORD =",
        } for i in range(7)]
        return ("## Summary\nnits\n## Findings\n## Verdict\nApprove with comments\n```json\n"
                + _json.dumps({"verdict": "Approve with comments", "summary": "nits",
                               "findings": findings, "whats_good": []})
                + "\n```\n")


class TestNitCapLogging(unittest.TestCase):
    def test_nit_cap_is_logged_in_cli_path(self):
        # Dogfood Dec 4: the CLI path silently dropped over-cap nits
        # (protocol.run_review logs them). The run log must say so.
        files = [load_file(FIXTURE)]
        result = Reviewer(_NitProvider()).review(files, description="dogfood nit-cap test")
        nits = [f for f in result.contract_findings if f.severity == "Nit"]
        self.assertEqual(len(nits), 5)
        self.assertTrue(any(e["action"] == "nit cap applied" and "dropped 2" in e["detail"]
                            for e in result.run_log), result.run_log)


class TestSelfCheckCliPrints(unittest.TestCase):
    def test_self_check_skips_print_in_cli_scripts(self):
        # Dogfood Dec 4: ergo_doorkeeper.py (a CLI demo) collected 7+
        # false "leftover debug code" hits for print(), which is its
        # output channel, not a debug leftover.
        from codereview.inputs import CodeFile
        from codereview.reviewer import self_check_findings
        cli = CodeFile(path="cli.py", language="Python", content=(
            "import argparse\n\n"
            "def main():\n"
            "    print('hello')\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n"))
        self.assertEqual(self_check_findings([cli], "a proper description here"), [])
        plain = CodeFile(path="lib.py", language="Python",
                         content="def f():\n    print('debug')\n")
        hits = self_check_findings([plain], "a proper description here")
        self.assertTrue(any("debug" in f.explanation for f in hits))


if __name__ == "__main__":
    unittest.main()
