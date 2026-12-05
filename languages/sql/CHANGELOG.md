# Changelog

All notable changes to this pack are documented here.
Versioning: patch = wording only; minor = new rules; major = severity or verdict change (requires a full golden-suite pass).

## 1.0.0 — 2026-12-03

Initial release. Rules added:
- `sql.migrations.reversible` — D9, Major
- `sql.migrations.long-lock` — D9, Major
- `sql.migrations.non-concurrent-index` — D9, Major
- `sql.migrations.unbatched-backfill` — D6, Major
- `sql.migrations.destructive-no-rollback` — D9, Blocker
- `sql.perf.missing-index` — D6, Major
- `sql.migrations.data-in-schema` — D9, Major
