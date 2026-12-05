# Changelog

All notable changes to this pack are documented here.
Versioning: patch = wording only; minor = new rules; major = severity or verdict change (requires a full golden-suite pass).

## 1.0.0 — 2026-12-03

Initial release. Rules added:
- `ts.readability.magic-numbers` — D3, Minor (golden GC-03)
- `ts.types.any-type` — D1, Major
- `ts.types.unchecked-cast` — D1, Major
- `ts.correctness.await-in-foreach` — D1, Major
- `ts.reliability.unhandled-rejection` — D7, Major
- `ts.react.stale-hook-deps` — D1, Major
- `ts.security.innerhtml-xss` — D5, Blocker
- `ts.perf.query-in-loop` — D6, Major
