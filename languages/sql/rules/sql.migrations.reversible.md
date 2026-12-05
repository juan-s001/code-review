---
id: sql.migrations.reversible
dimension: D9
default_severity: Major
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
A migration with no down path (or a down that does not restore the data) cannot be rolled back, so a bad deploy becomes a manual recovery exercise under pressure.

## Detect
A migration file with no down/reverse operation, a down that drops the data the up created, or a reversible=False with no documented reason.

## Bad
```
-- up: ALTER TABLE users ADD COLUMN tier TEXT;
-- no down: the column (and any data written to it) cannot be removed cleanly
```

## Good
```
-- up: ALTER TABLE users ADD COLUMN tier TEXT;
-- down: ALTER TABLE users DROP COLUMN tier;
```

## Reviewer guidance
- Ask what the rollback looks like in production, not just in development.
- Irreversible migrations need an explicit, written reason and a forward-fix plan.
- Data migrations need a reverse that restores the old values, not just the old schema.
