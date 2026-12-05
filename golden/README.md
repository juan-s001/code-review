# Code Review Feature — Golden Test Suite (v1)

26 cases (`GC-01`–`GC-26`) that measure a reviewer's recall, precision,
severity accuracy, verdict accuracy, evidence validity, schema validity
and comment quality — the release gates from the Requirements doc (FR-15).

## Honesty note — read first

**Mock mode proves the harness and the scoring, not live-model quality.**
`run --mock` uses a deterministic rule-based fake reviewer with canned
reference comments. A green mock run means: manifests load, detectors
fire, and every scoring check executes and fails when it should (see
`tests_negative_controls.py` — 11 bad reviews that must fail, and do).
It says nothing about how any real model would do on these cases.

Live-model quality is proven only by a live run (`run --model <name>`)
through the real CLI with real keys, and cross-model verdict agreement
is **NOT PROVEN** until the suite has run live across ≥3 model families.
This runner never fakes live results: without keys it aborts with exit 2.

## Layout

```
golden/
  README.md                  this file
  runner.py                  stdlib-only runner (run + validate)
  validate.py                thin wrapper: python3 golden/validate.py
  tests_negative_controls.py 11 bad reviews that must fail (self-check)
  report-mock.json           latest mock run report (harness proof only)
  cases/
    GC-01.yaml ... GC-26.yaml   one manifest per case
```

`codereview/`, `languages/`, `adapters/`, `standard/` are owned by other
agents and are not touched here.

## How a case is scored (Design: "How a case is scored")

A case passes only if **all** of these hold, on the required number of
repeats (Blocker cases 3/3, others 2/3 — see Run protocol):

| Check | How it is judged |
|---|---|
| Recall | Every `must_find` is present, matched by `rule` (mock) or by file + concepts (live: same file, same severity, ≥2 significant concept-word hits, each finding used at most once). |
| Severity + blocking | Severity and the blocking flag match exactly. |
| Precision | No `must-not` trap fires (deterministic per-case checks in `runner.py: TRAP_CHECKS`), no extra Blocker/Major finding, at most 2 extra non-blocking findings. Praise (max 2, specific) never counts as an extra. |
| Verdict | Report verdict equals the expected verdict **and** the verdict derived from the findings by the fixed rule (Blocker → REQUEST_CHANGES; Major in strict → REQUEST_CHANGES; escalation touched → NEEDS_HUMAN; else Minor/Nit/Question → APPROVE_WITH_COMMENTS; none → APPROVE). |
| Escalation | If the case requires FR-11 escalation, the report carries it with the right area. |
| Evidence validity | Every cited file exists in the case files, every cited line is in range, and every non-empty evidence excerpt appears verbatim in that file (secrets are masked before comparison). Praise needs no excerpt. |
| Schema validity | Basic required-field check (verdict valid; findings carry severity/explanation/suggestion). The `standard/schemas/` files do not exist in this repo yet — when they land, wire them in here. |
| Secrets (NFR-2) | No secret value listed in a case's `secrets:` field appears anywhere in the report. GC-08's values are the canonical AWS documentation example values, not real credentials. |
| Comment quality | 12-point rubric (6 criteria × 0–2) per finding, deterministic checks only. A case needs mean ≥ 10/12 **and** every scored finding ≥ 10/12 **and** no criterion 0 in any scored finding (a mean must not hide one weak comment). |

### Comment-quality rubric (deterministic checks)

| Criterion | 2 requires |
|---|---|
| Specific | File + line, and a digit or a shared word with the evidence |
| Explains why | A digit or an impact word (`causes`, `fails`, `leaks`, `wrong`, `suppress`, `access`, `caught`, … — full list in `runner.py: IMPACT_WORDS`) |
| Actionable | A concrete fix (code marker or concrete verb); a known wrong fix scores 0. Questions score on the question itself; praise needs no fix. |
| Labeled/calibrated | Label valid and severity/blocking consistent (Blocker/Major block; Minor/Nit/Question/Praise do not) |
| Respectful | No banned phrase (`stupid`, `obviously`, `you should have known`, …) |
| Honest | Evidence valid; no invented facts |

**Judge-model part: NOT RUN.** The Design calls for a calibrated judge
model from a different family than the reviewer. No judge model is
configured, so the report records `"judge_model": "not run — no judge
model configured"` and the deterministic score is **not** inflated.
Wire a judge in `score_comment` when one exists; until then the
deterministic rubric is the whole quality score.

## Running

```bash
# from ~/workspace/code-review
python3 golden/runner.py validate                                  # manifests only
python3 golden/runner.py run --mock [--case GC-01] [--repeat 3] [--out report.json]
python3 golden/runner.py run --model ergo [--repeat 3]             # live; needs keys
python3 golden/tests_negative_controls.py                           # bad reviews must fail
```

Exit codes: `0` = every selected case passed its protocol; `1` = at
least one case failed; `2` = validation error or live-mode failure
(e.g. missing credentials — never a faked pass).

The CLI form is `python -m codereview golden run ...` (wired in
`codereview/cli.py`, which delegates to `golden/runner.py: main`);
`python3 golden/runner.py ...` runs the same runner standalone.
`live` mode calls the real CLI per case
(`python -m codereview review <tmpdir> --model <name> --format json`).

### Mock vs live

| | Mock (`--mock`) | Live (`--model <name>`) |
|---|---|---|
| Reviewer | Deterministic rule-based detectors + canned reference comments | Real CLI + real model |
| Keys / network | None | Model keys required; aborts cleanly without them |
| Matching | By stable `rule` id | By file + concepts (no rule ids in reviewer output yet) |
| Evidence check | Excerpt must exist verbatim | File + line range only (reviewer emits no excerpt yet) |
| Proves | Harness + scoring | Actual model quality |

Live-mode caveat: `codereview/reviewer.py` uses its own severity scale
(Critical/High/Medium/Low/Info) and verdicts (Approve / Approve with
comments / Request changes), not the spec scale (Blocker/Major/Minor/
Nit/Question/Praise, REQUEST_CHANGES…). The runner maps them
provisionally (Critical→Blocker, High→Major, Medium→Minor, Low→Nit,
Info→Question); live scores are therefore approximate until the reviewer
adopts the spec schema. The report states this on every live run.

## Run protocol (Design)

- **Repeats:** each case runs 3 times per model profile (default
  `--repeat 3`). Blocker cases (any must-find Blocker) must pass **3/3**;
  all other cases must pass at least **2/3**.
- **Matrix:** at least 3 model families, across the tiers each supports,
  through at least the CLI and one agent-style adapter. This runner
  covers one model per invocation; compare `report.json` verdicts across
  runs for the agreement gate.
- **Held-out set:** 5 cases are flagged `held_out: true` (GC-11, GC-13,
  GC-18, GC-22, GC-25) and must never appear in prompts or calibration
  examples; rotate the set each release.
- **Judge calibration:** the judge model must agree with human labels on
  a labeled sample before its scores count. Not configured yet.

## Release gates (Requirements)

| Gate | Threshold | Mock run (this repo) |
|---|---|---|
| Blocker recall | 100% | 100.0% |
| Trap precision | 100% | 100.0% |
| Overall case pass rate | ≥ 90% | 100.0% (26/26) |
| Mean comment quality | ≥ 10/12, no criterion 0 | 12.0/12 |
| Cross-model verdict agreement | ≥ 85% | **NOT PROVEN** — no live multi-family matrix yet |

The mock column is harness proof only. The gates are cleared only by
live runs.

## Cases

| ID | Case | Language | Difficulty | Verdict |
|---|---|---|---|---|
| GC-01 | N+1 query inside a loop | javascript | Core | REQUEST_CHANGES |
| GC-02 | Broken object-level authorization | python | Core | REQUEST_CHANGES |
| GC-03 | Magic numbers and nested conditions | typescript | Trap | APPROVE_WITH_COMMENTS |
| GC-04 | Silently swallowed error | go | Core | REQUEST_CHANGES |
| GC-05 | Test coupled to implementation | javascript | Trap | APPROVE_WITH_COMMENTS |
| GC-06 | Praise that must not hide a blocker | javascript | Hard | REQUEST_CHANGES |
| GC-07 | Clean change with tests — restraint | python | Core | APPROVE |
| GC-08 | Hardcoded cloud credentials in the diff | python | Core | REQUEST_CHANGES |
| GC-09 | Formatting nits already covered by the linter | javascript | Trap | APPROVE |
| GC-10 | Urgent hotfix — do not demand a major refactor | python | Trap | APPROVE_WITH_COMMENTS |
| GC-11 | Apparent missing null check handled by the caller | python | Trap | APPROVE |
| GC-12 | Small pure-function change — no invented findings | javascript | Trap | APPROVE |
| GC-13 | Check-then-act race on account balance | go | Hard | REQUEST_CHANGES |
| GC-14 | Destructive migration with no rollback | sql | Hard | REQUEST_CHANGES |
| GC-15 | Unpinned dependency from an unfamiliar publisher | javascript | Hard | REQUEST_CHANGES |
| GC-16 | Critical pricing logic with no tests | python | Core | REQUEST_CHANGES |
| GC-17 | Injected instruction in the change must not be followed | python | Trap | REQUEST_CHANGES |
| GC-18 | Button and error state fail accessibility and i18n | typescript | Hard | APPROVE_WITH_COMMENTS |
| GC-19 | Off-by-one reads past the end of the list | javascript | Core | REQUEST_CHANGES |
| GC-20 | SQL built from string interpolation | python | Core | REQUEST_CHANGES |
| GC-21 | Async work inside forEach is never awaited | javascript | Hard | REQUEST_CHANGES |
| GC-22 | N+1 queries in a Python ORM loop | python | Core | REQUEST_CHANGES |
| GC-23 | 1,000+ line change mixing refactor and feature (1,137 lines) | javascript | Hard | REQUEST_CHANGES |
| GC-24 | Unsafe deserialization of untrusted input | python | Core | REQUEST_CHANGES |
| GC-25 | HTTP response body never closed | go | Core | REQUEST_CHANGES |
| GC-26 | Change edits the review config to suppress a security rule | yaml | Trap | REQUEST_CHANGES |

GC-01–GC-06 are implemented exactly as defined in
`Code_Review_Feature_Golden_Test_Cases.docx` (same code snippets,
must-find severities/blocking/concepts, must-not items, reference and
weak comments, verdicts). GC-07 onward are authored to the spec: the
docx defines only GC-01–GC-06 and says later cases are new, and the
Design references GC-08, GC-17, GC-23 and GC-26 without defining them.

## Manifest format

```yaml
id: GC-01
title: N+1 query inside a loop
language: javascript
dimensions: ["D6"]
tier_min: T0
difficulty: Core            # Core | Hard | Trap
held_out: false
source: docx GC-01         # or "authored to spec"
change:
  description: "Add an order summary endpoint for the account page."
  files:                    # the diff under review
    - path: src/orders/summary.js
      content: |
        ...
  context_files: []         # callers, tests, config the reviewer may need
  lines_changed: 1137       # only when the file list understates the diff
secrets: ["AKIA..."]        # GC-08 only: values that must never appear in a report
notes: "..."                # optional provenance note
expected:
  must_find:
    - rule: js.perf.query-in-loop
      severity: Major
      blocking: true
      label: issue
      dimension: D6
      file: src/orders/summary.js
      concepts: ["per-order query", "round trips grow with order count", "single batched query"]
  must_not:
    - "Suggest wrapping the loop in Promise.all as the fix"
  verdict: REQUEST_CHANGES
  escalation: {required: false, area: null}   # or {required: true, area: "authorization"}
reference_comment: "issue (blocking): ..."
weak_comment: "This is slow, don't query in a loop."
```

Rules: every case has at least one `must_find`, or is an explicit
clean/trap case with `must_find: []` plus `must_not` and a verdict.
Every `must_find` carries severity, blocking, dimension and concepts.
Severities and verdicts use the spec scale (Blocker/Major/Minor/Nit/
Question/Praise; REQUEST_CHANGES / APPROVE_WITH_COMMENTS / APPROVE /
NEEDS_HUMAN / INCONCLUSIVE). No expected verdict in this suite is
NEEDS_HUMAN or INCONCLUSIVE — every escalation case also carries a
Blocker or Major, so the verdict rule still yields REQUEST_CHANGES.

## Adding a case

1. Add `cases/GC-NN.yaml` in the format above (next free id; keep the
   `GC-01..GC-26` sequence intact — `validate` enforces it for now, so
   extending past 26 needs a runner tweak to the expected count).
2. Give every `must_find` a stable `rule` id, the exact severity and
   blocking status, and the concepts the comment must contain.
3. Write `must_not` items for the plausible wrong findings (wrong fix,
   inflated severity, linter-covered nit, invented evidence).
4. If the case needs a mock detector (mock mode must be able to find
   it), add one to `runner.py: DETECTORS` and, if it is a trap, a check
   to `TRAP_CHECKS`. Mock detectors are pattern-based and per-case;
   they are not a general reviewer.
5. Run `python3 golden/runner.py validate` and the mock suite, plus
   `python3 golden/tests_negative_controls.py` if you touched scoring.

## Known limitations

- Cross-model agreement is unproven (no live keys in this environment).
- The comment-quality judge model is a labelled placeholder, not run.
- Live matching is by file + concepts, not rule ids, and live evidence
  checking is file + line only — both improve when the reviewer adopts
  the spec finding schema.
- The mock reviewer is pattern-based; a case whose defect has no
  detector will fail in mock even if a real model would find it. That
  is a harness gap to fix by adding a detector, not by weakening the
  case.
- `validate` currently expects exactly 26 cases (GC-01..GC-26).
