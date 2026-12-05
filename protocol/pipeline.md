# Review protocol — 7 stages, 1 verification gate

A candidate that fails verification is dropped. One that is plausible but
unproven becomes a question. One that needs more evidence loops back to
context gathering, at most twice by default, then is downgraded to a question.

## Stages

| Stage | What happens | Exit criterion |
|---|---|---|
| 1 Intake | Resolve the change (range, PR or patch), load layered configuration, detect languages and load packs, apply path exclusions | Change identified; configuration and packs resolved |
| 2 Intent and triage | Read the description, linked issue and commit messages. Measure size and plan chunks of about 400 lines or fewer. Mark escalation areas | Intent summary, chunk plan and risk list written |
| 3 Gather context | Read the full changed functions, callers, callees, tests, configuration and docs. Ingest CI, linter and scanner results | Context sufficient per chunk, or the gap is noted in `not_reviewed` |
| 4 Dimension passes | For each chunk, review in four groups: (a) correctness, concurrency and reliability (D1, D10, D7); (b) security (D5); (c) design, complexity and performance (D2, D3, D6); (d) tests, compatibility, documentation, hygiene and style (D4, D9, D11, D12, D13, D14, D8) | Candidate findings with evidence, or a reasoned "no issue" per dimension |
| 5 Verify (gate) | Re-read the cited code for each candidate. Confirm the claim, check it is not already handled elsewhere, and confirm the severity | Each candidate is kept, downgraded to a question, sent back for context, or dropped |
| 6 Consolidate | Merge duplicates (by fingerprint), rank by severity, cap nits (default 5), add specific praise | Final finding list |
| 7 Verdict and report | Compute the verdict by rule, render JSON, Markdown and SARIF, list what was not reviewed, record versions | Report validates against schemas/report.schema.json |

## Context loops

Stage 5 may loop back to stage 3 for more evidence, at most 2 times by
default (`MAX_CONTEXT_LOOPS`). After that the candidate is downgraded to
a question, never silently kept as a confident finding.

## Incremental re-review (FR-10)

On later commits, the protocol re-enters at stage 2 with only the new
delta. Stage 5 first checks whether earlier findings were addressed:
findings whose evidence is gone are marked resolved, a human's resolution
or override is respected and shown rather than overwritten, and resolved
findings are never repeated.

## Context priority (when the budget is tight)

1. The changed hunks with their full enclosing functions or classes.
2. Callers and callees of the changed symbols.
3. The tests that cover the changed code, and the ones that are missing.
4. Types, interfaces and configuration the change depends on.
5. Documentation, architecture decision records and the linked issue.
6. Project standards: contribution guide, style guide and code owners file.

Anything cut is listed in the report's `not_reviewed` section.

The local runner (T0/CLI) fetches context read-only where the files
exist locally (FR-3): callers/callees and tests for changed symbols
are searched in the reviewed files and, when a repo root is known,
the repo tree; local imports and configuration are resolved the same
way. What was fetched is recorded per item; what could not be fetched
(a local module that does not exist, a callee that cannot be resolved
without a repo root, a linked doc the local runner cannot reach) is
recorded as a gap with its reason, never silently claimed as covered.
Coverage is the fraction of applicable priority items gathered (see
`standard/verdict.md`); a gap lowers it, and a low coverage yields
INCONCLUSIVE by rule 2.

## Chunking

Chunks stay near the 400-line guidance (P10), keep a module together
with its tests, and never split a function across chunks when a boundary
is visible. Generated, vendored and excluded files are skipped and named.

## Run log (NFR-11)

Every run records what was read, which tools ran, and what was skipped
and why. The log stores hashes and metadata, not code, unless explicitly
enabled.

## Fail closed

When a safety condition cannot be met — e.g. the configuration is
unreadable — the verdict is INCONCLUSIVE with the reason, never an approval.
