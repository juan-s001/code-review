"""Output-parser tests — JSON preferred, Markdown fallback."""
import json
import unittest

from codereview.reviewer import parse_model_output

JSON_REVIEW = """## Summary
Login is unsafe.
## Findings
### [Critical] SQL injection — `app.py:8` (CWE-89)
User input is interpolated into SQL.
**Fix:** Use a parameterized query.
## What's good
- Clear function names.
## Verdict
Request changes
```json
{"verdict": "Request changes", "summary": "Login is unsafe.",
 "findings": [{"severity": "Critical", "file": "app.py", "line": 8,
   "title": "SQL injection", "explanation": "User input is interpolated into SQL.",
   "fix": "Use a parameterized query.", "ref": "CWE-89", "dimension": "Security"}],
 "whats_good": ["Clear function names."]}
```
"""

MD_ONLY_REVIEW = """## Summary
Two issues found.
## Findings
### [High] Hardcoded secret — `app.py:4`
A password is in source.
**Fix:** Move it to an env var / secrets manager.
## What's good
- Small module.
## Verdict
Request changes
"""


class TestParser(unittest.TestCase):
    def test_parses_json_block_and_ranks(self):
        result = parse_model_output(JSON_REVIEW, model="m", provider="p")
        self.assertEqual(result.verdict, "Request changes")
        self.assertEqual(len(result.findings), 1)
        f = result.findings[0]
        self.assertEqual((f.severity, f.file, f.line), ("Critical", "app.py", 8))
        self.assertEqual(f.ref, "CWE-89")
        self.assertEqual(f.dimension, "Security")
        self.assertEqual(result.whats_good, ["Clear function names."])

    def test_markdown_fallback_when_no_json(self):
        result = parse_model_output(MD_ONLY_REVIEW)
        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].title, "Hardcoded secret")
        self.assertEqual(result.findings[0].line, 4)
        self.assertIn("env var", result.findings[0].fix)

    def test_verdict_derived_from_severity_when_missing(self):
        result = parse_model_output(MD_ONLY_REVIEW.replace("## Verdict\nRequest changes\n", ""))
        self.assertEqual(result.verdict, "Request changes")

    def test_unparsable_output_does_not_claim_approve(self):
        result = parse_model_output("hello, nice code!")
        self.assertNotEqual(result.verdict, "Approve")
        self.assertEqual(len(result.findings), 1)

    def test_to_json_round_trips(self):
        result = parse_model_output(JSON_REVIEW)
        data = json.loads(result.to_json())
        self.assertEqual(data["verdict"], "Request changes")
        self.assertEqual(data["counts"], {"Critical": 1})

    def test_to_markdown_contains_severity_and_fix(self):
        result = parse_model_output(JSON_REVIEW)
        md = result.to_markdown()
        self.assertIn("[Critical]", md)
        self.assertIn("app.py:8", md)
        self.assertIn("parameterized", md)


if __name__ == "__main__":
    unittest.main()
