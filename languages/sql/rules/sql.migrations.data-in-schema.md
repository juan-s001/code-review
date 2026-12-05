---
id: sql.migrations.data-in-schema
dimension: D9
default_severity: Major
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
Mixing a data migration into a schema migration couples the deploy to the data: a slow data step blocks the schema change, and a rollback has to undo both.

## Detect
A migration that both alters the schema and updates rows, or a data migration that depends on application code that may change under it.

## Bad
```
-- one migration: ALTER TABLE + UPDATE of every row + application-model reference
```

## Good
```
-- migration 1 (schema): ALTER TABLE orders ADD COLUMN status TEXT;
-- migration 2 (data, separate release): batched backfill of status
```

## Reviewer guidance
- Schema first, data second, in separate migrations and preferably separate releases.
- Data migrations must not depend on application models — use raw SQL with fixed column lists.
- If the data step is slow, it blocks the deploy: say how slow, in rows and time.
