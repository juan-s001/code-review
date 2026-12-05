---
id: sql.migrations.destructive-no-rollback
dimension: D9
default_severity: Blocker
applies_to: [flyway, alembic, rails-migrations]
golden: []
---

## Intent
A destructive operation (drop table/column, truncate) with no backup and no rollback path destroys data permanently if the deploy is wrong.

## Detect
DROP TABLE / DROP COLUMN / TRUNCATE / DELETE without a WHERE, with no backup, no expand/contract step, and no documented restore plan.

## Bad
```
ALTER TABLE users DROP COLUMN legacy_id;  -- data gone, no backup, no restore
```

## Good
```
-- 1. stop writing the column, 2. back it up, 3. drop it in a later release after the retention window
-- backup: CREATE TABLE users_legacy_id_backup AS SELECT id, legacy_id FROM users;
```

## Reviewer guidance
- Data loss is a Blocker by the severity scale; a destructive migration is never a Minor.
- Require a backup and a retention window before the drop, and a separate release for it.
- A DROP without a backup is a finding even in a 'cleanup' migration.
