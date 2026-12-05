# code-review — thorough review, any model

A quick, standalone code reviewer (v1.1.0). One senior-level prompt,
one output format — and the model behind it is swappable: **Muse,
Gemini, Claude, Ergo, Kimi, or any OpenAI-compatible model**. The
reviewer never knows which model it's talking to; each model is a
thin adapter behind one `complete(prompt, system, max_tokens)` call.

## v1.1.0 — what changed

- **One review path:** CLI and `protocol.run_review` now share the
  same stage-5 verification gate, the same context gathering, and
  the same incremental `--previous` filter — no more two reviewers
  with the same name.
- **Live-matrix runner:** `python -m codereview golden run
  --live-matrix --models ergo,claude,gemini,kimi,muse` runs
  GC-01–GC-26 3× per model and computes cross-family verdict
  agreement. Skips models without keys, never fakes a result.
  See `golden/LIVE_RUNBOOK.md` — full 5-model matrix ≈ $10.
- **Dogfooded:** 11 reviews across ai-101, code-review itself, and
  the Doorkeeper release tree. Mock precision 60.9% overall,
  100% for Blockers; verification gate caught 14/14 planted bad
  findings. 9 fixes, each with a test. See `docs/DOGFOOD.md`.
- **CI pilot:** GitHub + GitLab workflows for this repo,
  advisory-only, fail on exit 10/11/12/1, no auto-merge.
  See `docs/PILOT.md`.
- **Known issue, not yet fixed:** when *every* file is excluded,
  the CLI falls back to sending excluded paths to the model
  (IR-C4). That needs a fail-closed decision.

Cross-model verdict agreement (≥85% across ≥3 families) is still
**NOT PROVEN** — it needs a live run with real keys. Mock green
proves the harness and scoring only.

## v1.0.0 — core engine + bundle

The portable bundle (`VERSION`, `standard/`, `protocol/`, `schemas/`,
`prompts/`, `profiles/`) carries the review standard: principles P1–P15
+ A1–A6, dimensions D1–D14, severity scale, verdict precedence, the
7-stage protocol with verification gate, FR-11 escalation areas, and
JSON Schemas for findings, reports and config. The core engine
(`codereview/findings.py`, `verdict.py`, `render.py`, `security.py`,
`config.py`, `protocol.py`, `signals.py`) computes the verdict by a
deterministic rule (exit codes 0/10/11/12), fingerprints findings so
they survive line shifts, redacts secrets, reports prompt-injection
attempts as Blocker/D5 findings without ever following them, and
renders JSON (canonical), Markdown and SARIF from the same findings.

```bash
python -m codereview review path/to/file.py --model ergo --format json   # canonical report
python -m codereview review path/to/file.py --model claude --format sarif
python -m codereview review path/to/file.py --self-check                  # FR-14 author mode
python -m codereview self-check path/to/file.py
python -m codereview review path/to/file.py --signals checks.json --strictness standard
```

Every report carries an intent summary, verdict + rule trace, findings,
dimension status for all D1–D14, a not-reviewed list, versions and a
config hash. Layered config: builtin < org < repo `.codereview/config.yml`
< flags; suppressions need a reason + expiry date and security /
data-loss / correctness suppressions are rejected at load.

Security first (injection, secrets, authz, memory safety / CWE),
then correctness, performance, maintainability, and missing tests.
Every finding is severity-ranked with a real `file:line`, an
explanation, a concrete fix, and a CWE/OWASP ref when it applies.
Verdict: **Approve / Approve with comments / Request changes**.

No keys are stored anywhere in this repo. Keys come from env vars
only (see `.env.example`). Nothing here touches Doorkeeper or ai-101.

## Quickstart

```bash
cd ~/workspace/code-review
# Ergo only: pip install boto3   (other models need nothing — stdlib only)
cp .env.example .env   # fill in ONLY the key(s) you use; .env is gitignored

# See what's available (works with no keys set)
python -m codereview list-models

# Inspect the prompt without spending tokens or needing a key
python -m codereview review tests/fixtures/vulnerable_sample.py --model claude --dry-run

# Live review (Ergo is the default)
python -m codereview review path/to/file.py --model ergo
python -m codereview review path/to/dir --model claude --format json --out review.json
python -m codereview review diff --model gemini            # unstaged git diff
python -m codereview review diff:main --model kimi          # git diff main...HEAD
```

`--help` works on every command: `python -m codereview review --help`.

## Env vars

| Model | Env var | Default model | Notes |
|---|---|---|---|
| Muse | `MUSE_API_KEY`, `MUSE_BASE_URL` | `muse-spark` | OpenAI-compatible. Set `MUSE_BASE_URL` to your endpoint; override model with `MUSE_MODEL`. |
| Gemini | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | `gemini-2.5-pro` | Google GenAI REST. Override: `GEMINI_MODEL`. |
| Claude | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` | Anthropic Messages API. Max strength: `ANTHROPIC_MODEL=claude-opus-4-5`. |
| Ergo | `AWS_BEARER_TOKEN_BEDROCK` | `global.amazon.ergo-1.0` | Bedrock Converse, region `us-west-2`. Needs `boto3`. Ergo always reasons — output floor is 8192 tokens. |
| Kimi | `MOONSHOT_API_KEY` | `kimi-k2` | Moonshot, `https://api.moonshot.ai/v1`. Override: `MOONSHOT_MODEL`. |
| Generic | `OPENAI_COMPATIBLE_API_KEY`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_MODEL` | `gpt-4o` | Any OpenAI-compatible vendor. |

Missing key? The CLI tells you exactly which var to set and exits
code 1 (tool error) — no traceback.

## Cost note (Ergo)

Ergo on Bedrock global profile: **$1 / $3 per million input / output
tokens** (cache reads $0.03/M). A typical single-file review is a few
thousand input tokens + ~2–4k output — roughly a cent. A large diff
review stays well under $0.10.

## Add a new model in <10 lines (config only)

For any OpenAI-compatible API, add an entry to `codereview.yaml` —
no code change:

```yaml
models:
  - name: deepseek
    provider: openai-compatible
    model: deepseek-chat
    base_url: https://api.deepseek.com/v1
    api_key_env: DEEPSEEK_API_KEY
```

Then: `DEEPSEEK_API_KEY=... python -m codereview review app.py --model deepseek`

A non-OpenAI-compatible model needs one thin adapter in
`codereview/providers/` implementing `complete()` (~40 lines; see
`claude.py` as the template) plus one line in `config.py`.

## Two-axis mode (optional)

Adapted from the `code-review` skill: Standards vs Spec, reported
separately and never merged, because a change can pass one and fail
the other.

```bash
python -m codereview review diff:main --model claude --mode two-axis \
  --spec docs/spec.md --standards CONTRIBUTING.md CODING_STANDARDS.md
```

Without `--spec`, the Spec axis reports "no spec available" instead
of inventing one.

## Output format

Markdown by default (`--format json` for machine use). Each finding:
severity, `file:line`, title, explanation, concrete fix, CWE/OWASP
ref when security. Line numbers are validated against the real
input — a cited line past end-of-file is flagged `[line unverified]`
rather than silently trusted. See `examples/example-output.md` for a
sample (produced by the test fake provider, not a live model call).

## Verdict rules (FR-9)

Computed by a deterministic rule in `codereview/verdict.py`, never by
free-form judgment (full text: `standard/verdict.md`). First rule that
matches wins:

1. **REQUEST_CHANGES** — any open Blocker, or any open Major in strict
   or standard profiles.
2. **INCONCLUSIVE** — coverage below the profile minimum (0.7
   strict/standard, 0.5 lenient), or unreadable config (fail closed).
3. **NEEDS_HUMAN** — no blocking findings, but the change touches an
   escalation area (FR-11, see below).
4. **APPROVE_WITH_COMMENTS** — only non-blocking findings remain.
5. **APPROVE** — no findings above praise.

**Judgment call (v1.0.0):** in the **lenient** profile an open Major
does not block, so a lone open Major in lenient yields
APPROVE_WITH_COMMENTS, not APPROVE. The literal rule-4 list
(Minor/Nit/Question) would leave that case unhandled; the intended
reading is "any open non-blocking finding", and a Major in lenient is
non-blocking by rule 1.

## Escalation areas (FR-11)

Changed paths are scanned against `protocol/escalation.yaml`
(`codereview/protocol.py::scan_escalation`, wired into the review
path) plus any `escalate.add` paths from the review config. A change
touching an escalation area with no blocking findings yields
NEEDS_HUMAN. Areas: authentication, authorization, cryptography,
payments, data migrations, new dependencies, infrastructure
permissions, concurrency primitives.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | APPROVE / APPROVE_WITH_COMMENTS |
| 10 | REQUEST_CHANGES |
| 11 | NEEDS_HUMAN |
| 12 | INCONCLUSIVE (unreadable config — fail closed) |
| 1 | Tool error: missing file, unknown model, missing credential, provider error |
| 2 | Pure CLI usage error (bad flags, missing args — argparse's own exit) |

## Golden suite (FR-15)

26 cases (`GC-01`–`GC-26`) measuring recall, precision, severity
accuracy, verdict accuracy, evidence validity, schema validity and
comment quality. See `golden/README.md` for the scoring rubric.

```bash
python -m codereview golden validate                       # manifests only
python -m codereview golden run --mock [--case GC-01] [--repeat 3] [--out report.json]
python -m codereview golden run --model ergo [--repeat 3]  # live; needs keys
python -m codereview golden run --live-matrix --models ergo,claude,gemini  # live, ≥3 families
```

**Mock vs live — read this before trusting a green run.**
`--mock` uses a deterministic rule-based fake reviewer with canned
reference comments. A green mock run proves the **harness and the
scoring** (manifests load, detectors fire, checks fail when they
should). It says **nothing** about how any real model would do on
these cases. Live-model quality is proven only by a live run through
the real CLI with real keys, and cross-model verdict agreement
(≥85% across ≥3 model families) is **NOT PROVEN** until such a matrix
exists. The mock column in `golden/README.md` is harness proof only;
the gates are cleared only by live runs. Never report mock results
as model quality.

## Tests

Stdlib `unittest` only — no pytest needed:

```bash
python3 -m unittest discover -s tests -v
```

130 tests, all passing (v1.1.0): verdict/fingerprint/secrets/
injection/suppressions/chunking/SARIF/schema, prompt builder, output
parser, reviewer end-to-end against an intentionally vulnerable
fixture (`tests/fixtures/vulnerable_sample.py`: SQL injection +
hardcoded secret) using a fake provider, input loading, CLI behaviour
(help, exit-code mapping, dry-run), the v1.0.0 integration gaps
(exit codes, golden CLI wiring, escalation scan, lenient-Major
verdict, finding defaults), and the `codereview-ci` wrapper
(verdict exit codes pass through, tool errors map to 1).

Other validators (all stdlib, all green in v1.1.0):

```bash
python3 languages/validate.py    # 95 rules across 13 packs — OK
python3 adapters/smoke_test.py   # 7 tests — OK
python3 golden/runner.py validate  # 26 cases — OK
python3 golden/tests_negative_controls.py  # 11 bad reviews must fail — OK
```

## Layout

```
codereview/                   core engine (v1.1.0)
  __init__.py  __main__.py    package entry; `python -m codereview`
  cli.py                      review / list-models / self-check / golden
  config.py                   model registry + layered review config (IR-C1..C4)
  inputs.py                   file / directory / git diff loading
  reviewer.py                 prompt, parser, line validation, Reviewer
  findings.py                 finding contract, fingerprint, validate, dedupe/rank
  verdict.py                  deterministic verdict rule + exit codes (FR-9)
  protocol.py                 7-stage protocol, verify gate, escalation scan (FR-11)
  render.py                   JSON (canonical) / Markdown / SARIF
  security.py                 secret redaction, prompt-injection detection (NFR-1/2)
  signals.py                  linter/CI/scanner ingest, duplicate filtering (FR-4)
  providers/                  Muse, Gemini, Claude, Ergo, Kimi, generic
standard/                     the portable standard: principles P1–P15 + A1–A6,
                              dimensions D1–D14, severity scale, verdict rules
protocol/                     pipeline.md (7 stages), escalation.yaml (FR-11 areas)
schemas/                      finding / report / config JSON Schemas
prompts/                      intake, intent, gather, dimension passes, verify,
                              consolidate, verdict prompt fragments
profiles/                     per-model profiles (muse, gemini, claude, ergo, kimi)
tests/                        unittest suite + vulnerable fixture
golden/                       26-case golden suite (FR-15) + runner + manifests
languages/                    13 language packs, 95 rules (LP-1..LP-8)
adapters/                     MCP server, agent skill, prompt bundle, CI, CLI wrapper
docs/                         TRACEABILITY.md (requirements -> code map)
codereview.yaml               optional model additions
CHANGELOG.md                  version history
.env.example                  placeholder env var names only
```

## Add a language pack / rule / model

- **Rule:** copy `languages/_template/rules/_example.md`, add the id
  to the pack's `pack.yaml` (and `severity_floor` for security rules),
  run `python3 languages/validate.py`. Full guide:
  `languages/README.md`.
- **Pack:** copy `languages/_template/`, fill in `pack.yaml` + at
  least 5 rules, run the validator, add golden coverage before
  release.
- **Model:** see "Add a new model in <10 lines" above
  (`codereview.yaml` for OpenAI-compatible APIs, or one thin adapter
  in `codereview/providers/`).
