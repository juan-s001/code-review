---
id: sql.migrations.unbatched-backfill
dimension: D6
default_severity: Major
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
A backfill that updates every row in one statement holds locks and generates WAL for the whole table at once, and a failure restarts from zero.

## Detect
A single UPDATE / DELETE over a whole large table, or a data migration with no LIMIT / batching / progress tracking.

## Bad
```
UPDATE orders SET status = 'open' WHERE status IS NULL;  -- one statement, whole table, long lock
```

## Good
```
-- backfill in batches of 1,000 with a pause, tracking the last processed id
UPDATE orders SET status = 'open' WHERE status IS NULL AND id > :last_id ORDER BY id LIMIT 1000;
```

## Reviewer guidance
- Quantify it: how many rows, how long the lock is held, how much WAL is generated.
- Batches must be idempotent and resumable: a failed batch restarts from the last id, not from zero.
- Run backfills outside the deploy when the table is large.
