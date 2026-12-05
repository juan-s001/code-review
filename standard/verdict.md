# Verdict — precedence and trace format

The verdict is computed from findings by a fixed rule (FR-9), never by
free-form judgment. The first rule that matches wins. Implemented in
`codereview/verdict.py` (`compute_verdict`); at tier T0 the model must
print its rule trace so a grader can check each step.

## Precedence

1. **REQUEST_CHANGES** — any open Blocker, or any open Major in strict or standard profiles.
2. **INCONCLUSIVE** — coverage < profile.min_coverage (default 0.7; strict/standard 0.7, lenient 0.5), or configuration unreadable (fail closed).
3. **NEEDS_HUMAN** — no blocking findings, but an escalation area (FR-11) is touched.
4. **APPROVE_WITH_COMMENTS** — only non-blocking findings remain (any open Minor, Nit or Question).
   **Judgment call (v1.0.0):** in the **lenient** profile an open Major is
   non-blocking (rule 1 does not fire for it), so a lone open Major in
   lenient also yields APPROVE_WITH_COMMENTS rather than falling through
   to APPROVE. The literal rule-4 list (Minor/Nit/Question) would leave
   that case unhandled; the intended reading is "any open non-blocking
   finding", and a Major in lenient is non-blocking by rule 1. Implemented
   in `codereview/verdict.py` (`compute_verdict`, rule 4 includes
   `profile == "lenient" and severity == "Major"`) and covered by
   `tests/test_integration_v1.py::TestLenientMajorVerdict`.
5. **APPROVE** — no findings above praise.

`open` = findings with `status == "open"` (resolved/overridden findings do not count).

## Coverage — what the number means

Coverage is computed identically in both review paths
(`codereview/protocol.py::coverage_for`, used by
`protocol.run_review` and `Reviewer.review`):

- Start from **context coverage**: the fraction of *applicable*
  context-priority items (`protocol/pipeline.md`, items 1–6) that
  were actually gathered. An item is applicable only when there was
  specific context to fetch (changed symbols for callers/callees and
  tests, imports for types/config, a linked doc for docs). Items with
  nothing to fetch are not applicable and do not penalise coverage;
  items whose context exists but could not be fetched are gaps and do.
- Subtract **0.1 per hard shortfall**: an excluded file, a failed
  chunk, truncated input. Context gaps are already priced into
  context coverage and are not double-counted.

The old formula (`1.0 − 0.1 × len(not_reviewed)`) counted every
`not_reviewed` entry — including context gaps — so an ordinary
protocol review scored 0.6 and came out INCONCLUSIVE while the CLI
path, which never recorded those gaps, gave NEEDS_HUMAN for the same
input. That disagreement is fixed by the shared helper above; the
verdict *rules* are unchanged, only the coverage *input* is now
honest.

## Precedence decision — escalation vs low coverage

Rule 2 governs over rule 3: **when an escalation area is touched
and coverage is below the profile minimum, the verdict is
INCONCLUSIVE, not NEEDS_HUMAN.** The escalation area is still
reported (`escalation_touched=true` and the run log names it), but a
review that lacked the context to judge safely must not present as a
routine human hand-off. When coverage is at or above the minimum,
a touched escalation area yields NEEDS_HUMAN as before. Both paths
apply this through the same `compute_verdict` call, so they cannot
disagree.

## Trace format

The trace is a list of strings, one per step evaluated, e.g.:

- `open findings: 3; profile=strict; coverage=1.00 (min 0.70); escalation_touched=false`
- `rule 1: open Blocker(s) f-3a91 -> REQUEST_CHANGES`

## CLI exit codes

| Verdict | Exit code |
|---|---|
| APPROVE / APPROVE_WITH_COMMENTS | 0 |
| REQUEST_CHANGES | 10 |
| NEEDS_HUMAN | 11 |
| INCONCLUSIVE | 12 |
| Tool error (missing file, unknown model, missing credential, provider error) | 1 |
| Pure CLI usage error (bad flags, missing args — argparse's own exit) | 2 |

Exit 1 is for tool errors; exit 2 is reserved for argparse usage
errors only. Config errors are not tool errors: an unreadable review
config fails closed to INCONCLUSIVE (exit 12).
