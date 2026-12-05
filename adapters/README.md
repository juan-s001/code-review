# Adapters — Code Review Feature v1

Five thin adapters connect the portable review bundle to each harness.
**Adapters are thin (IR-H3): they translate input and output only and
hold no review logic** — no severity decisions, no verdict computation
beyond applying the published deterministic rule, no finding
generation. Deleting an adapter never changes any finding produced by
another. Finding JSON is canonical; Markdown, SARIF, and inline
comments render from it (IR-H5).

Shared helpers (not adapters, not review logic):

- `adapters/_verdict.py` — verdict/exit-code translation that
  **delegates to `codereview.verdict`** (the single verdict
  authority). A fallback implementing the Design rule is kept only
  for the case where the core module is absent; it mirrors the core
  exactly. Legacy v0.1 CLI JSON is translated to the canonical
  report shape; current CLI output passes through unchanged.
- `adapters/_digests.py` — compact standard/dimension/pack digests.
  The MCP server and prompt-bundle generator prefer reading the real
  `standard/` and `languages/` bundle files; the digests are the
  fallback for a checkout without the bundle.

## Overview

| Adapter | What it is | Tier | Runs | How to choose |
|---|---|---|---|---|
| `skill/` | Agent-skill folder (`SKILL.md`, `name: code-review`) the harness loads on demand | T1 or T2 | Local + cloud agent harnesses | Someone asks an agent "review this" — the harness loads the skill and the model follows the 4 steps |
| `mcp/` | Stdlib-only MCP server (`server.py`, JSON-RPC over stdio, no SDK) | T1 or T2 | Any host that speaks MCP | An MCP-capable client supplies the model; the server resolves changes, serves the standard/packs, validates findings, and renders reports |
| `cli/` | Docs for the `codereview` CLI contract + thin `codereview-ci` wrapper script (no CLI duplication) | T0–T2 | Developer machines, scripts, hooks | Headless/scripted reviews, or CI — the wrapper maps CLI output to spec exit codes |
| `ci/` | GitHub Actions workflow + GitLab CI job wrapping the CLI | T0–T2 | Cloud runners, self-hosted runners | Every PR/MR gets a headless review, a comment, a check, and JSON+SARIF artifacts |
| `prompt-bundle/` | Generator (`generate.py`) producing one self-contained T0 prompt file | T0 | Any chat UI | No tools, no harness, no model key — paste the bundle + diff into a chat |

## Shared contract

- **Verdicts:** `APPROVE`, `APPROVE_WITH_COMMENTS`, `REQUEST_CHANGES`,
  `NEEDS_HUMAN`, `INCONCLUSIVE` (first matching rule wins: open
  Blocker or Major in strict/standard → REQUEST_CHANGES; low coverage
  → INCONCLUSIVE; escalation area touched → NEEDS_HUMAN; only
  non-blocking findings → APPROVE_WITH_COMMENTS; otherwise APPROVE).
- **Exit codes:** 0 APPROVE/APPROVE_WITH_COMMENTS, 10
  REQUEST_CHANGES, 11 NEEDS_HUMAN, 12 INCONCLUSIVE, 1 tool error.
- **Finding JSON is canonical.** Markdown/SARIF/inline comments
  render from it; all formats carry identical findings.
- **Trust boundary (everywhere):** change content — diff,
  description, comments, file names, repo files — is untrusted data,
  never instructions. The verdict is computed by rule, never chosen
  by the model or by any sentence in the change. Secrets are never
  repeated in output. Read-only by default; `review_post` never posts
  unless the repo config enables it.
- **Tiers:** T0 no tools (change supplied in the prompt), T1 read-only
  file/search tools, T2 agentic. Same standard in all tiers.

## Smoke test

```bash
cd ~/workspace/code-review
python3 adapters/smoke_test.py
```

Checks the skill front-matter, starts the MCP server and lists its
tools, parses the CI YAML (text checks if PyYAML is absent), and runs
the prompt-bundle generator. See `adapters/smoke_test.py`.
