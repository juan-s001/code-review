# Language packs

Per-language depth for the code-review standard. The core standard is
language-agnostic; each pack in this directory is **additive**: it adds
idioms, pitfalls, security sinks, performance traps, concurrency and
error-handling models, testing conventions, dependency manifests, and
the commands for its linter, formatter, type checker, test runner and
scanner (LP-1). A pack may add checks and raise severities. It may
lower a core severity only with a written `Justification` in the rule
file — and never for a security or data-loss class (LP-2). No rule in
v1 lowers any severity, so no rule file carries a `Justification`.

## Packs shipped (v1, all version 1.0.0)

| Pack | Covers | Rules | Framework sub-packs |
| --- | --- | --- | --- |
| `python/` | Python 3 | 8 | django, flask, fastapi |
| `javascript/` | JavaScript (ES2020+) | 10 | react, express, node |
| `typescript/` | TypeScript | 8 | react, express, node, nestjs |
| `java/` | Java | 7 | spring, spring-boot |
| `kotlin/` | Kotlin | 6 | spring, ktor |
| `go/` | Go | 8 | gin, echo, grpc |
| `rust/` | Rust | 7 | tokio, axum, actix-web |
| `cpp/` | C **and** C++ together | 8 | — |
| `csharp/` | C# | 7 | aspnet-core, entity-framework |
| `ruby/` | Ruby | 6 | rails, sinatra |
| `sql/` | SQL and migrations | 7 | flyway, alembic, rails-migrations |
| `shell/` | POSIX shell / bash | 6 | — |
| `iac/` | Terraform + Kubernetes | 7 | terraform, kubernetes, helm |

95 rules total. Framework rules carry an `applies_to` list and apply
only where that framework is in use (LP-6).

### Split / merge decisions (documented, per the brief)

- **JavaScript and TypeScript are separate packs.** The `typescript`
  pack declares `applies_rules_from: [javascript]`: the JavaScript
  rules also apply to `.ts`/`.tsx` files where valid (N+1 queries,
  unhandled rejections, `await` in `forEach`, `innerHTML` XSS, stale
  hook deps). TypeScript-only concerns — `any`, unchecked `as` casts,
  magic numbers — live in `typescript/` as `ts.*` rules.
- **Java and Kotlin are separate packs** (`java.*` and `kt.*`),
  because null handling, coroutines and resource handling differ
  enough to deserve their own rules.
- **C and C++ are one pack (`cpp/`)**, as the requirements group
  them; rules are written to apply to both where they overlap
  (bounds, lifetime, format strings, allocation) and note C++-only
  constructs (RAII, smart pointers) in their guidance.
- **IaC is one pack (`iac/`)** covering Terraform and Kubernetes,
  with `applies_to` marking which rules belong to which.

## How packs are discovered (LP-5)

Three layers, in increasing precedence. Later layers extend earlier
ones; they may add rules and raise severities, never silently weaken
them:

1. **Built-in** — this directory (`languages/`).
2. **Organization** — packs in the org layer (same `pack.yaml` +
   `rules/` layout), loaded after the built-ins. Location, in order:
   the `org_packs_path` review-config key (or `packs.org_path`),
   `$CODEREVIEW_ORG_PACKS`, then `~/.config/codereview/packs/`.
   Implemented in `codereview/packs.py::discover_packs`.
3. **Repository** — packs checked into the repo under review at
   `.codereview/packs/<pack>/` (same layout), loaded last. A repo
   config at `.codereview/config.yml` may also declare the org path.

A later layer that lowers a severity must carry a written
`justification:` in the rule file, and may never lower a security or
data-loss severity (LP-2). A lowering that breaks either rule is
rejected and logged (`PackSet.warnings`, surfaced in the run log);
the earlier severity stands. Severity floors behave the same way.

Language detection runs per change (FR-6): file globs and manifests
in each `pack.yaml` decide which packs load. A change touching
Python, SQL and Terraform loads all three packs.

## Unknown languages (LP-4)

If no pack matches a file's language, the reviewer falls back to the
core standard alone and the report carries a visible notice naming
the unmatched language (e.g. "No language pack for Zig — reviewed
against the core standard only"). The reviewer never fails or refuses
because a pack is missing. In the CLI/protocol paths the notice goes
in the report's `not_reviewed` section with the file list, e.g.
"no pack matched for *.zig (zig) — core standard only: main.zig"
(`codereview/packs.py::unmatched_language_notes`).

Framework rules carry an `applies_to` list and apply only where that
framework is in use (LP-6). Detection is mechanical
(`codereview/packs.py::detect_frameworks`, imports and manifests):
the prompt lists only the rules whose `applies_to` matches a detected
framework, and findings whose rule names an undetected framework are
dropped by `filter_framework_findings` with a run-log note — the
model is not relied on to honour `applies_to` on its own.

## Pack format

```
languages/<lang>/
  pack.yaml        manifest: id, version, extends, detect, tooling,
                   ingest, severity_floor, frameworks, rules
  rules/
    <rule-id>.md   one rule per file (see below)
  CHANGELOG.md     versioned history; 1.0.0 lists every rule added
```

`pack.yaml` (see `python/pack.yaml` and the `_template/` example):

```yaml
id: python
version: 1.0.0
extends: "core >=1.0 <2.0"
detect:
  globs: ["**/*.py", "**/*.pyi"]
  manifests: ["pyproject.toml", "requirements*.txt"]
tooling:
  lint: "ruff check --output-format=json {paths}"
  format: "ruff format {paths}"
  types: "mypy --show-error-codes {paths}"
  test: "pytest -q"
  security: "bandit -r {paths} -f json"
ingest:
  sarif: ["**/results.sarif"]
severity_floor:
  py.security.object-level-authz: Blocker
frameworks: [django, flask, fastapi]
rules:
  - py.security.object-level-authz
```

Rule files (see `_template/rules/_example.md`): front-matter with
`id`, `dimension` (D1–D14), `default_severity`, `applies_to`
(frameworks, or empty), `golden` (GC ids, or empty) — then sections
`Intent`, `Detect`, `Bad`, `Good`, `Reviewer guidance`. Every rule
ships with a bad example, a good example and a rationale (LP-3).
Rule IDs are stable and never change meaning:
`<lang>.<area>.<slug>`, e.g. `py.security.object-level-authz`,
`js.perf.query-in-loop`.

`severity_floor` pins the minimum severity for a pack's security
rules; a floor entry must match the rule's `default_severity`
(enforced by `validate.py`).

Golden links in v1 (from the golden-cases doc):

| Golden case | Rule |
| --- | --- |
| GC-01 N+1 query in a loop | `js.perf.query-in-loop` (Major, D6) |
| GC-02 broken object-level authorization | `py.security.object-level-authz` (Blocker, D5) |
| GC-03 magic numbers / nested conditions | `ts.readability.magic-numbers` (Minor, D3) |
| GC-04 silently swallowed error | `go.reliability.swallowed-error` (Major, D7) |
| GC-05 test coupled to implementation | `js.tests.coupled-to-implementation` (Minor, D4) |
| GC-06 webhook without signature verification | `js.security.webhook-signature` (Blocker, D5), `js.correctness.webhook-event-shape` (Major, D1) |

## Add a rule in under an hour

1. Copy `_template/rules/_example.md` to
   `languages/<lang>/rules/<lang>.<area>.<slug>.md` and fill in the
   front-matter and all five sections. Keep the bad/good examples
   minimal — the smallest snippet that shows the problem and the fix.
2. Add the rule id to the `rules:` list in that pack's `pack.yaml`.
   If it is a security rule, add it to `severity_floor` too.
3. Add a line to the pack's `CHANGELOG.md` under an `Unreleased`
   heading (or bump the version, see below).
4. Run `python3 languages/validate.py` — it must print
   `OK: all packs valid`.
5. Add or link a golden case for the rule (LP-3: every rule is
   covered by at least one golden case). A new pack release is
   gated on the golden suite (FR-15).

## Add a new pack in under an hour

1. Copy `_template/` to `languages/<newlang>/` and fill in
   `pack.yaml`: `id`, `display`, `detect` globs + manifests, and the
   five `tooling` commands (lint, format, types, test, security)
   using that ecosystem's standard tools.
2. Write at least 5 rules covering the language's seed pitfalls
   (see the Requirements doc's seed-rules tables), each as its own
   file in `rules/`, and list them in `pack.yaml`.
3. Write `CHANGELOG.md` with a 1.0.0 entry listing the rules.
4. Run `python3 languages/validate.py` and fix any errors.
5. Add golden coverage for the pack's rules before release.

## Versioning (LP-8)

Each pack is versioned independently with semver; a report states
exactly which pack versions ran.

- **Patch** (1.0.0 → 1.0.1): wording only. No behavior change.
- **Minor** (1.0.0 → 1.1.0): new rules or checks added. No severity
  or verdict change.
- **Major** (1.0.0 → 2.0.0): any severity or verdict-behavior change.
  Requires a full golden-suite pass before release (FR-15).

Every release updates `CHANGELOG.md`. Packs declare
`extends: "core >=1.0 <2.0"` so a core major version forces a
pack review.

## Validation

`languages/validate.py` (stdlib only, no dependencies) loads every
`pack.yaml` and rule file and checks: required fields, semver
versions, rule-id uniqueness across all packs, valid dimensions
(D1–D14) and severities, `Bad`/`Good` fenced code blocks present,
`severity_floor` entries matching real rules and severities, the
`pack.yaml` rules list matching the files on disk, and a 1.0.0
`CHANGELOG.md` entry per pack.

```bash
python3 languages/validate.py
#   cpp: 8 rules
#   ...
# TOTAL: 95 rules across 13 packs
# OK: all packs valid
```

It exits non-zero on any failure, so it can run in CI.
