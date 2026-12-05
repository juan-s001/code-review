# CI adapters — GitHub Actions + GitLab CI

Both wrap the CLI headless via `adapters/cli/codereview-ci` (which
runs `python -m codereview review --format json` and maps the verdict
to the spec exit codes). Both are advisory by default in the sense
that a human still owns the merge — but the check **fails** on
`REQUEST_CHANGES` (exit 10), on tool error (1), and on
`INCONCLUSIVE` (12); `NEEDS_HUMAN` (11) also fails, so an escalation
area cannot be merged without a human looking.

## Setup — GitHub Actions

1. Copy `github-action.yml` to `.github/workflows/code-review.yml`.
2. Set the model key as a **repository secret** (name depends on the
   model; see the `codereview` README — e.g. `ANTHROPIC_API_KEY`,
   `GEMINI_API_KEY`, `MUSE_API_KEY`, `MOONSHOT_API_KEY`,
   `AWS_BEARER_TOKEN_BEDROCK` for Ergo). **Never hardcode a key** in
   the workflow or the repo.
3. Optional repo variables: `CODEREVIEW_MODEL` (default `claude`),
   `CODEREVIEW_PROFILE` (`strict` default, `standard`, `lenient`).
4. Least-privilege permissions (already in the file):
   `contents: read`, `pull-requests: write` (PR comment),
   `checks: write` (check run). No other scopes.

## Setup — GitLab CI

1. Merge the `code-review` job from `gitlab-ci.yml` into your
   `.gitlab-ci.yml` (or `include:` it).
2. Set the model key as a **masked CI/CD variable** (same names as
   above). Never hardcode it.
3. Optional variables: `CODEREVIEW_MODEL`, `CODEREVIEW_PROFILE`.
4. Provide runners tagged `linux`, `macos`, `windows` for the full
   matrix (IR-E5). If you only have Linux runners, delete the
   `macos`/`windows` matrix entries — the job still works.
5. MR notes are posted with `CI_JOB_TOKEN`; the token needs `api`
   scope for the notes endpoint, otherwise posting warns and the
   artifacts still carry the report.

## Behaviour (both)

| Behaviour | How |
|---|---|
| Trigger | PR/MR events: opened, synchronize/updated, reopened |
| Checkout | Ephemeral runner checkout; no interactive prompts (IR-E2) |
| Cache | Keyed on change SHA + hash of config/standard/packs/adapters + profile + model; a new commit misses and re-runs only the new delta (incremental, FR-10) |
| Report | Posted as a PR comment / MR discussion (Linux job only, to avoid triplicates) + check/pipeline status |
| Failure | REQUEST_CHANGES (10), NEEDS_HUMAN (11), INCONCLUSIVE (12), tool error (1) fail the check; APPROVE / APPROVE_WITH_COMMENTS (0) pass |
| Artifacts | `review.json` (canonical), `review.sarif` (code-scanning dashboards), `review.md` (human), retained 30 days |

## Secrets — what is needed and what is not

- **Needed:** exactly one model API key (or Bedrock bearer token for
  Ergo), supplied by the platform's secret store. The workflows read
  it only from the environment.
- **Never needed / never stored:** VCS tokens beyond the platform's
  built-in token (`github.token` / `CI_JOB_TOKEN`), user passwords,
  or any other credential. The review never executes changed code.

## Known limitations

- The CLI returns spec exit codes directly (0/10/11/12/1; see
  `adapters/cli/README.md`), so `codereview-ci` is a pass-through
  for verdict codes and maps only real tool/usage failures to 1.
  (Earlier versions of this file said the v0.1 CLI always exited 0;
  that is no longer true.)
- SARIF is rendered from the JSON report by the core renderer
  (`codereview.render.render_sarif`, no server, no model call). The GitLab `sast:` report
  attachment is best-effort: GitLab expects its own code-quality
  schema, so treat `review.sarif` as the dashboard artifact and
  `review.json` as canonical.
- The GitLab `diff:` target uses
  `CI_MERGE_REQUEST_DIFF_BASE_SHA` (falling back to the target branch
  SHA). If your GitLab version does not provide the diff-base
  variable, the job reviews the target-branch range instead.
