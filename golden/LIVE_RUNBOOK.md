# Live matrix runbook — code-review golden suite v1

How to prove the release gates live: run GC-01–GC-26 three times per
model across ≥3 model families, then read the dated report. This is
Step 1 ("prove it live") for Code Review Feature v1.0.0.

## The one command

From `~/workspace/code-review`:

```bash
python -m codereview golden run --live-matrix --models ergo,claude,gemini,kimi,muse
```

Variants:

```bash
# One model only (still writes a matrix report; cross-model gate NOT PROVEN)
python -m codereview golden run --live-matrix --models claude

# Fewer repeats (default is 3; Blocker cases need 3/3, others 2/3)
python -m codereview golden run --live-matrix --models ergo,claude,gemini --repeat 3

# Single case, for a smoke test (agreement is computed over that case only)
python -m codereview golden run --live-matrix --models ergo,claude,gemini --case GC-01

# Same runner, standalone (no CLI wrapper)
python3 golden/runner.py run --live-matrix --models ergo,claude,gemini,kimi,muse
```

## Keys — one env var per model (values never printed or stored)

| Model | Env var(s) | Notes |
|---|---|---|
| ergo | `AWS_BEARER_TOKEN_BEDROCK` | Bedrock Converse, us-west-2. Also needs `boto3` (`pip install boto3`). An AWS profile / `AWS_ACCESS_KEY_ID` also counts as configured. |
| claude | `ANTHROPIC_API_KEY` | Default model `claude-sonnet-4-5`; override with `ANTHROPIC_MODEL`. |
| gemini | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | Default model `gemini-2.5-pro`; override with `GEMINI_MODEL`. |
| kimi | `MOONSHOT_API_KEY` | Default model `kimi-k2`; override with `MOONSHOT_MODEL`. |
| muse | `MUSE_API_KEY` **and** `MUSE_BASE_URL` | Both are required: the built-in base URL is a placeholder (`https://api.muse.ai/v1`). Override model with `MUSE_MODEL`. |

Set them in your shell (or a local `.env` — gitignored, never committed).
Check what is set without ever printing a value:

```bash
python -m codereview list-models
```

A model with no usable key is **skipped, not faked**: the report logs
the skip with the exact env var missing, the model contributes no data,
and the cross-model gate stays NOT PROVEN. No key value ever appears
in stdout or in a report — only set/not-set.

## Expected cost (per full matrix run: 26 cases × 3 repeats = 78 reviews per model)

Token assumption for the estimate below: ~5k input + ~3k output tokens
per review (a typical single-file review is a few thousand input tokens
+ ~2–4k output; GC-23 is a 1,137-line change and costs more). These are
order-of-magnitude estimates, not quotes — re-check the vendor pricing
page before a big run.

| Model | List price (per 1M tokens, in/out) | Est. cost, full 78-review run |
|---|---|---|
| ergo | **$1 / $3** (README; Bedrock global profile, cache reads $0.03/M) | ~$1.10 |
| claude (Sonnet 4.5) | $3 / $15 (Anthropic list, checked Dec 4, 2026) | ~$4.70 |
| gemini (2.5 Pro) | $1.25 / $10 for prompts ≤200K tokens ($2.50 / $15 above 200K) | ~$2.85 |
| kimi (K2) | $0.60 / $2.50 (Moonshot API) | ~$0.85 |
| muse (Muse Spark) | Check current vendor pricing — no public list price confirmed for this runbook | Unknown; check before running |

Full 5-model matrix at the rates above: roughly **$10**. The dearest
model (Claude) dominates; Ergo + Kimi together are ~$2.

Model-availability caveats (Dec 4, 2026 — verify before running):
- Claude Sonnet 4.5: one pricing tracker reports it retired Nov 30,
  2026, replaced by Sonnet 5.5. If `claude-sonnet-4-5` no longer
  resolves, set `ANTHROPIC_MODEL` to the current Sonnet id and note the
  substitution in the report.
- Gemini 2.5 Pro: Google deprecated the `gemini-2.5-pro` id Dec 1, 2026
  and re-routes it to a newer Flash model at different rates. If the
  run no longer hits 2.5 Pro, set `GEMINI_MODEL` to the intended model
  and note the substitution.

## Expected runtime

- Each live review is one model call (up to 8,192 output tokens; Ergo
  floors at 8,192). The runner allows 300s per case.
- Budget roughly **30–90s per review**, i.e. **~40–120 minutes per
  model** for 78 reviews, sequential. The full 5-model matrix is
  therefore **several hours** if run back-to-back in one shell.
- Run models in parallel shells if you want it faster (one
  `--live-matrix --models <one>` per shell), then compare the dated
  reports — or just run the single command and let it finish.
- `--case GC-01` is the fast smoke test: 3 reviews for one model,
  a few minutes at most.

## What it writes

Dated reports in `golden/reports/` (created on first run):

```
golden/reports/live-matrix-YYYY-MM-DD-HHMM.json
golden/reports/live-matrix-YYYY-MM-DD-HHMM.md
```

The JSON is the record: per-model full suite results, per-model gates,
cross-model agreement, and every disagreement with findings verbatim.
The `.md` is the human-readable summary. Neither file ever contains a
key value. Case secrets (GC-08) are masked as `[REDACTED]` in the
verbatim disagreement text.

## How to interpret the report

### Gates (Requirements: "Release gates", Design: release gates)

| Gate | Threshold | Where it is in the report |
|---|---|---|
| Blocker recall | 100% | `per_model[<model>].summary.blocker_recall_pct` / per-model gates table |
| Trap precision | 100% | `per_model[<model>].summary.trap_precision_pct` |
| Overall case pass rate | ≥90% | `per_model[<model>].summary.overall_pass_pct` |
| Mean comment quality | ≥10/12, no criterion 0 | `per_model[<model>].summary.mean_comment_quality`; per-finding scores are in each case's `runs[].detail` |
| Cross-model verdict agreement | ≥85% across ≥3 families | `cross_model.agreement_pct` + `cross_model.proven` |

Per-case protocol (Design): each case runs 3 times; Blocker cases
(any must-find Blocker) must pass **3/3**, all other cases **2/3**.
A case "passes" only if recall, severity/blocking, precision,
verdict, escalation, evidence, schema, secrets, and comment quality
all hold on that run.

### Cross-model agreement, precisely

- Per case, each model's verdict is the **majority verdict across its
  3 runs**.
- Agreement = fraction of agreeing model-pairs, averaged over cases
  (pairwise, not "all agree or nothing"). `per_pair_agreement_pct`
  shows every pair, so you can see which family diverges.
- The gate is **proven only when ≥3 families ran live AND agreement
  is ≥85%**. With 0–2 families the report says `proven: false` and
  `actual: "NOT PROVEN — …"`; that is the honest state, not a failure
  of the models that did run.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | ≥3 families ran, every per-model gate passed, agreement ≥85% |
| 1 | ≥3 families ran, but a gate failed (see which gate in the report) |
| 2 | <3 families ran (including the all-skipped case), or a usage/validation error — cross-model gate NOT PROVEN |

An all-skipped run exits **2**, writes the report, and states NOT
PROVEN. That is the designed behaviour when no keys are present: it
proves the runner works end-to-end without ever faking a live result.

### Disagreements

`disagreements` lists every case where the models' majority verdicts
differ, with each model's verdicts per run, pass/fail, and the first
run's findings **verbatim** (severity, file, line, explanation,
suggestion). Read these before trusting the agreement number: a 90%
agreement that hides a Blocker-vs-Approve split on a security case is
a different story from 90% with only Approve-vs-Approve-with-comments
splits.

### What the report does NOT prove

- **Severity/verdict mapping is provisional.** The reviewer emits its
  own scale (Critical/High/Medium/Low/Info; Approve / Approve with
  comments / Request changes), mapped to the spec scale
  (Blocker/Major/…; REQUEST_CHANGES/…) as Critical→Blocker,
  High→Major, Medium→Minor, Low→Nit, Info→Question. Live scores are
  approximate until the reviewer adopts the spec schema.
- **Live matching is by file + concepts**, not rule ids, and live
  evidence checking is file + line range only (the reviewer emits no
  excerpt yet).
- **Comment quality has no judge model.** The 12-point score is the
  deterministic rubric only; the report records
  `"judge_model": "not run — no judge model configured"`.
- **Mock is not live.** `golden run --mock` proves the harness and
  scoring only. Never report mock numbers as model quality, and never
  claim a live gate passes from mock data.

## Troubleshooting

- `SKIP <model>: missing env var(s): ...` — set the var listed and
  re-run. Only the skipped model needs re-running (`--models <model>`);
  merge reports by hand if you run models separately.
- `ERROR <model>: ... live review failed (exit 1)` — the CLI call
  failed (bad key, network, provider error). The model is recorded as
  errored, not passed; fix the cause and re-run that model.
- `boto3 is not installed` on the ergo skip line — `pip install boto3`.
- A single case failing 1/3 runs is normal variance; the protocol
  (3/3 for Blocker cases, 2/3 otherwise) is what decides pass/fail.
- If a model is flaky, re-run it alone; do not edit golden cases to
  make them pass. Cases are the fixed yardstick.
