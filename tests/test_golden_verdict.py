"""Golden derive_verdict must agree with the core verdict rule.

Dogfood Dec 4: golden/runner.py carried an inline copy of the verdict
rule with no coverage / INCONCLUSIVE branch and no profile, so the
scorer and the CLI could drift. derive_verdict now delegates to
codereview.verdict.compute_verdict (strict, coverage 1.0 — golden
reports carry no coverage, and under those inputs the delegation
agrees with the old inline rule exactly).
"""
import importlib.util
import unittest
from pathlib import Path

from codereview.verdict import compute_verdict

RUNNER_PATH = Path(__file__).resolve().parent.parent / "golden" / "runner.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("golden_runner", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _f(severity):
    return {"severity": severity, "status": "open", "id": f"f-{severity}"}


class TestGoldenVerdictParity(unittest.TestCase):
    def test_delegates_to_core_rule(self):
        runner = _load_runner()
        self.assertIsNotNone(runner._CORE_VERDICT)
        cases = [
            ([], False, "APPROVE"),
            ([_f("Blocker")], False, "REQUEST_CHANGES"),
            ([_f("Major")], False, "REQUEST_CHANGES"),
            ([_f("Minor")], False, "APPROVE_WITH_COMMENTS"),
            ([_f("Nit")], True, "NEEDS_HUMAN"),
            ([_f("Question")], True, "NEEDS_HUMAN"),
            ([], True, "NEEDS_HUMAN"),
            ([_f("Praise")], False, "APPROVE"),
            ([_f("Blocker"), _f("Minor")], True, "REQUEST_CHANGES"),
        ]
        for findings, esc, expected in cases:
            with self.subTest(findings=[f["severity"] for f in findings], esc=esc):
                self.assertEqual(runner.derive_verdict(findings, esc), expected)
                verdict, _ = compute_verdict(findings, profile="strict",
                                             coverage=1.0, escalation_touched=esc)
                self.assertEqual(verdict, expected)
