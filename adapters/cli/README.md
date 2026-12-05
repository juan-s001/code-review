# CLI adapter — `codereview`

This adapter does **not** duplicate the CLI. The CLI lives in
`codereview/cli.py` (`python -m codereview`); this folder only
documents its contract and ships a thin CI wrapper
(`codereview-ci`) that runs it headless and maps its output to the
feature-spec exit codes.

## CLI contract (Design doc + current implementation)

### Commands

| Command | Purpose | Status |
|---|---|---|
| `codereview review <target> --model <name>` | Review a file, directory, or git diff | Implemented |
| `codereview list-models` | List registered models and whether their API key env var is set | Implemented |
| `codereview self-check <target>` | Author self-review mode (FR-14): debug leftovers, unrelated changes, weak descriptions, TODOs without issue links | Implemented |
| `codereview golden run` | Run the golden evaluation suite (FR-15) | Implemented (v1.0.0) |
| `codereview golden validate` | Validate the golden manifests | Implemented (v1.0.0) |

`review` also accepts `--self-check` to run the author mode as part
of a review.

### `review` targets

- A file path: `review path/to/file.py`
- A directory: `review path/to/dir`
- Unstaged git diff: `review diff`
- Branch range: `review diff:<base>` (git diff `<base>...HEAD`)

### Flags

| Flag | Meaning |
|---|---|
| `--model <name>` | Model name (default `ergo`); see `list-models` |
| `--profile <id>` | Model profile id (muse, gemini, claude, ergo, kimi); overrides `--model` |
| `--strictness strict\|standard\|lenient` | Strictness profile (default `strict`). Never switches off security / data-loss / correctness blockers (IR-C3) |
| `--format md\|json\|sarif` | Output format (default `md`); JSON is the canonical report, SARIF for code-scanning dashboards |
| `--review-config <path>` | Path to review config (`.codereview/config.yml`). Defaults to repo config / the `review:` section of `--config` |
| `--out <file>` | Write output to this file instead of stdout |
| `--mode thorough\|two-axis` | `thorough` (default, ranked review) or `two-axis` (Standards vs Spec, reported separately) |
| `--spec <file>` | Spec file for two-axis mode (without it the Spec axis reports "no spec available") |
| `--standards <files...>` | Standards docs for two-axis mode |
| `--signals <file>` | Path to linter/CI/scanner JSON or SARIF to ingest (FR-4) |
| `--description <text>` | Change description / PR text (establishes intent, FR-1) |
| `--self-check` | Run FR-14 author mode as part of the review |
| `--dry-run` / `--prompt-only` | Print the exact prompt, no model call, no tokens, no key needed |
| `--max-tokens <n>` | Max output tokens (default 8192; Ergo floors at 8192) |
| `--config <path>` | Path to `codereview.yaml` (default `./codereview.yaml` if present) |

### Output formats

- **JSON** (`--format json`): canonical report per
  `schemas/report.schema.json` — intent, verdict (`{verdict, trace,
  escalation_touched}`), findings (full contract: id, fingerprint,
  label, decoration, severity, dimension, location, evidence,
  explanation, suggestion, confidence, rule, verified, status),
  dimension status, not-reviewed list, versions, config hash, usage,
  run log.
- **Markdown** (default): human report — summary, verdict trace,
  findings grouped by severity, praise, dimensions, limits.
- **SARIF** (`--format sarif`): Blocker/Major → error, Minor →
  warning, Nit/Question → note, Praise → none.

### Exit codes (feature spec — shared contract)

| Code | Verdict |
|---|---|
| 0 | APPROVE or APPROVE_WITH_COMMENTS |
| 10 | REQUEST_CHANGES |
| 11 | NEEDS_HUMAN |
| 12 | INCONCLUSIVE |
| 1 | Tool error (missing file, unknown model, missing credential, provider error) |
| 2 | Pure CLI usage error (bad flags, missing args — argparse's own exit) |

The CLI returns these via `codereview/verdict.py::exit_code_for`
(`result.verdict_code`). Unreadable review config fails closed to
INCONCLUSIVE (exit 12).

### Verdict / severity vocabulary

The core now speaks the feature vocabulary natively
(`codereview/findings.py`, `codereview/verdict.py`): severities
Blocker/Major/Minor/Nit/Question/Praise, dimensions D1–D14, verdicts
APPROVE / APPROVE_WITH_COMMENTS / REQUEST_CHANGES / NEEDS_HUMAN /
INCONCLUSIVE, computed by the deterministic rule in
`codereview/verdict.py::compute_verdict` (returns
`(verdict, trace)`). Adapters delegate to it
(`adapters/_verdict.py`); the legacy v0.1 translation path in that
module is only for old CLI JSON.

## CI wrapper — `codereview-ci`

```bash
adapters/cli/codereview-ci --model ergo --target diff:main --out review.json
```

Runs the CLI headless with `--format json`, normalises the output to
the canonical report (pass-through for current CLI output,
translation for legacy v0.1 output), writes it to `--out` (when
given), prints the verdict, and exits with the spec exit code
(0/10/11/12/1). Pass-through flags: `--model`, `--target`, `--out`,
`--mode`, `--spec`, `--standards`, `--max-tokens`, `--config`,
`--strictness`, `--review-config`. Any extra arguments are forwarded
to `python -m codereview review`. Requires no model key for
`--dry-run`. The wrapper is now mostly a pass-through — the CLI
itself returns spec exit codes — but CI keeps calling the wrapper so
one place owns the mapping.

## CLI gaps found (for the integration agent — all closed in v1.0.0)

Re-checked Dec 3, 2026 against the core as landed. Most gaps from the
first pass are now closed (`--format sarif`, `self-check` command and
`--self-check` flag, spec exit codes, `codereview/verdict.py`,
`--strictness`, `--review-config`, feature-spec verdicts and finding
contract). The three remaining gaps from the first pass were closed
by the v1.0.0 integration pass:

1. **Error exit code is 1, not 2, for input/provider errors — CLOSED.**
   `codereview/cli.py` returns 1 for a missing file, unknown model,
   missing credential, and provider errors (spec: 1 = tool error).
   Exit 2 is now reserved for argparse usage errors. The
   `codereview-ci` wrapper passes verdict exit codes (0/10/11/12)
   through and maps only real tool/usage failures to 1 (it previously
   mapped any CLI failure to 1, which would have turned a
   REQUEST_CHANGES exit 10 into a 1).
2. **`golden run` command — CLOSED.** `python -m codereview golden run
   [--mock] [--model ...] [--case GC-01] [--repeat 3] [--out file]` and
   `python -m codereview golden validate` delegate to
   `golden/runner.py: main` (imported by path, no logic copied).
3. **Major in a lenient profile — CLOSED (judgment call documented).**
   `codereview/verdict.py::compute_verdict` rule 4 already counts a
   lone open Major in lenient as non-blocking, yielding
   APPROVE_WITH_COMMENTS rather than falling through to APPROVE.
   The reading ("any open non-blocking finding", and a Major in
   lenient is non-blocking by rule 1) is documented in
   `standard/verdict.md` rule 4 and covered by
   `tests/test_integration_v1.py::TestLenientMajorVerdict`.
