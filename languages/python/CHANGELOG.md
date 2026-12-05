# Changelog

All notable changes to this pack are documented here.
Versioning: patch = wording only; minor = new rules; major = severity or verdict change (requires a full golden-suite pass).

## 1.0.0 — 2026-12-03

Initial release. Rules added:
- `py.security.object-level-authz` — D5, Blocker (golden GC-02)
- `py.correctness.mutable-default-arg` — D1, Major
- `py.correctness.overbroad-except` — D7, Major
- `py.security.unsafe-deserialization` — D5, Blocker
- `py.security.string-sql-shell` — D5, Blocker
- `py.concurrency.blocking-in-async` — D10, Major
- `py.reliability.missing-context-manager` — D7, Major
- `py.perf.n-plus-one-orm` — D6, Major
