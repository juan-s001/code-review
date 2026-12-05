---
id: sql.migrations.non-concurrent-index
dimension: D9
default_severity: Major
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
Creating an index without CONCURRENTLY locks the table for writes for the whole build, which on a large table is an outage window.

## Detect
CREATE INDEX (without CONCURRENTLY) on a table that is written in production, or an index build inside a transaction that forbids concurrent builds.

## Bad
```
CREATE INDEX idx_orders_user ON orders (user_id);  -- locks writes for the whole build
```

## Good
```
CREATE INDEX CONCURRENTLY idx_orders_user ON orders (user_id);  -- no write lock; run outside a transaction
```

## Reviewer guidance
- CONCURRENTLY cannot run inside a transaction block — the migration must be structured for it.
- Ask for the build time estimate on production-sized data.
- The same applies to DROP INDEX CONCURRENTLY and to REINDEX.
