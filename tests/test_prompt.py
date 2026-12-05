"""Prompt-builder tests — pure functions, no model calls."""
import unittest

from codereview.inputs import CodeFile
from codereview.reviewer import build_review_prompt

SAMPLE = CodeFile(path="app.py", language="Python", content='x = 1\nprint(x)\n')


class TestPromptBuilder(unittest.TestCase):
    def test_prompt_includes_security_first_and_numbered_code(self):
        system, prompt = build_review_prompt([SAMPLE])
        self.assertIn("SECURITY", prompt)
        self.assertIn("1| x = 1", prompt)
        self.assertIn("2| print(x)", prompt)
        self.assertIn("app.py", prompt)
        self.assertIn("senior", system.lower())

    def test_prompt_forbids_invented_line_numbers(self):
        _, prompt = build_review_prompt([SAMPLE])
        self.assertIn("ONLY", prompt)
        self.assertIn("line numbers", prompt.lower())

    def test_prompt_asks_for_verdict_and_json(self):
        _, prompt = build_review_prompt([SAMPLE])
        self.assertIn("Request changes", prompt)
        self.assertIn("```json", prompt)

    def test_two_axis_without_spec_says_no_spec_available(self):
        _, prompt = build_review_prompt([SAMPLE], mode="two-axis")
        self.assertIn("no spec available", prompt.lower())
        self.assertIn("Standards", prompt)
        self.assertIn("Spec", prompt)

    def test_two_axis_with_spec_includes_it(self):
        _, prompt = build_review_prompt(
            [SAMPLE], mode="two-axis", spec_text="The login must use parameterized queries.",
            standards_text="Use snake_case.",
        )
        self.assertIn("parameterized queries", prompt)
        self.assertIn("snake_case", prompt)


if __name__ == "__main__":
    unittest.main()
