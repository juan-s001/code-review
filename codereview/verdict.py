"""Deterministic verdict function (pure, no I/O, no model).

Precedence (first rule that matches wins), per Requirements/Design:
  1. REQUEST_CHANGES — any open Blocker, or any open Major in
     strict or standard profiles.
  2. INCONCLUSIVE — coverage < profile.min_coverage.
  3. NEEDS_HUMAN — an escalation area (FR-11) was touched.
  4. APPROVE_WITH_COMMENTS — only non-blocking findings remain
     (any open Minor, Nit or Question — and, in the lenient profile,
     any open Major, which does not block in lenient; see the
     judgment call documented in standard/verdict.md).
  5. APPROVE — no findings above praise.

Also returns a rule trace explaining which rule fired, so a grader
(T0) or a human can check each step. Default profile: strict,
min_coverage 0.7.
"""
from __future__ import annotations

VERDICTS = ("REQUEST_CHANGES", "INCONCLUSIVE", "NEEDS_HUMAN", "APPROVE_WITH_COMMENTS", "APPROVE")
EXIT_CODES = {"APPROVE": 0, "APPROVE_WITH_COMMENTS": 0, "REQUEST_CHANGES": 10,
              "NEEDS_HUMAN": 11, "INCONCLUSIVE": 12}
PROFILE_MIN_COVERAGE = {"strict": 0.7, "standard": 0.7, "lenient": 0.5}


def compute_verdict(
    findings,
    profile: str = "strict",
    coverage: float = 1.0,
    escalation_touched: bool = False,
    min_coverage: float | None = None,
) -> tuple[str, list[str]]:
    """Return (verdict, rule_trace). ``findings`` are contract Findings
    (or dicts with ``severity``/``status``/``id``). Pure and deterministic."""
    profile = profile if profile in PROFILE_MIN_COVERAGE else "strict"
    threshold = PROFILE_MIN_COVERAGE[profile] if min_coverage is None else min_coverage
    open_findings = [
        f for f in findings
        if (f.status if hasattr(f, "status") else f.get("status", "open")) == "open"
    ]
    trace: list[str] = []
    trace.append(
        f"open findings: {len(open_findings)}; profile={profile}; "
        f"coverage={coverage:.2f} (min {threshold:.2f}); escalation_touched={escalation_touched}"
    )

    def sev(f):
        return f.severity if hasattr(f, "severity") else f.get("severity")

    def fid(f):
        return f.id if hasattr(f, "id") else f.get("id", "?")

    blockers = [f for f in open_findings if sev(f) == "Blocker"]
    if blockers:
        trace.append(f"rule 1: open Blocker(s) {', '.join(fid(f) for f in blockers)} -> REQUEST_CHANGES")
        return "REQUEST_CHANGES", trace
    majors = [f for f in open_findings if sev(f) == "Major"]
    if profile in ("strict", "standard") and majors:
        trace.append(
            f"rule 1: open Major(s) {', '.join(fid(f) for f in majors)} "
            f"block in profile {profile} -> REQUEST_CHANGES"
        )
        return "REQUEST_CHANGES", trace
    if majors:
        trace.append(f"rule 1: open Major(s) present but profile {profile} (lenient) does not block on Major")
    if coverage < threshold:
        trace.append(f"rule 2: coverage {coverage:.2f} < min {threshold:.2f} -> INCONCLUSIVE")
        return "INCONCLUSIVE", trace
    if escalation_touched:
        trace.append("rule 3: escalation area touched (FR-11) -> NEEDS_HUMAN")
        return "NEEDS_HUMAN", trace
    rest = [f for f in open_findings if sev(f) in ("Minor", "Nit", "Question")
            or (profile == "lenient" and sev(f) == "Major")]
    if rest:
        trace.append(
            f"rule 4: only non-blocking findings remain "
            f"({', '.join(fid(f) for f in rest)}) -> APPROVE_WITH_COMMENTS"
        )
        return "APPROVE_WITH_COMMENTS", trace
    trace.append("rule 5: no open findings above praise -> APPROVE")
    return "APPROVE", trace


def exit_code_for(verdict: str) -> int:
    """CLI exit code: 0 APPROVE/APPROVE_WITH_COMMENTS, 10 REQUEST_CHANGES,
    11 NEEDS_HUMAN, 12 INCONCLUSIVE, 1 tool error (handled by caller)."""
    return EXIT_CODES.get(verdict, 1)
