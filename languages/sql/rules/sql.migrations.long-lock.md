---
id: sql.migrations.long-lock
dimension: D9
default_severity: Major
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
A schema change that takes a long exclusive lock on a large table blocks every read and write on that table for the duration — in production, that is downtime.

## Detect
ALTER TABLE ... ADD COLUMN with a non-null default, ALTER COLUMN type change, or ADD CONSTRAINT ... VALIDATE on a large table, with no concurrent or batched approach.

## Bad
```
ALTER TABLE orders ADD COLUMN status TEXT NOT NULL DEFAULT 'open';  -- rewrites the whole table under lock
```

## Good
```
-- 1. add nullable, 2. backfill in batches, 3. set NOT NULL, 4. add the default
ALTER TABLE orders ADD COLUMN status TEXT;
```

## Reviewer guidance
- Name the table size and the lock the statement takes — that is the impact.
- The expand/contract pattern (add nullable, backfill, constrain) is the fix.
- Require a measured estimate for large tables, not a guess.
