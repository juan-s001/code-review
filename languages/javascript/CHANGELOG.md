# Changelog

All notable changes to this pack are documented here.
Versioning: patch = wording only; minor = new rules; major = severity or verdict change (requires a full golden-suite pass).

## 1.0.0 — 2026-12-03

Initial release. Rules added:
- `js.perf.query-in-loop` — D6, Major (golden GC-01)
- `js.security.webhook-signature` — D5, Blocker (golden GC-06)
- `js.correctness.webhook-event-shape` — D1, Major (golden GC-06)
- `js.tests.coupled-to-implementation` — D4, Minor (golden GC-05)
- `js.correctness.implicit-coercion` — D1, Minor
- `js.reliability.unhandled-rejection` — D7, Major
- `js.correctness.await-in-foreach` — D1, Major
- `js.security.innerhtml-xss` — D5, Blocker
- `js.security.prototype-pollution` — D5, Major
- `js.react.stale-hook-deps` — D1, Major
