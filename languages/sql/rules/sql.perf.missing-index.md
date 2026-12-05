---
id: sql.perf.missing-index
dimension: D6
default_severity: Major
applies_to: []
golden: []
---

## Intent
A new query path with no index behind it scans the whole table on every call, and the cost grows with the table.

## Detect
A new WHERE / JOIN / ORDER BY on a column with no index, especially on a table that is large or growing, with no EXPLAIN evidence.

## Bad
```
SELECT * FROM orders WHERE user_id = 42;  -- seq scan on a 10M-row table, no index on user_id
```

## Good
```
CREATE INDEX CONCURRENTLY idx_orders_user ON orders (user_id);
-- verify with EXPLAIN ANALYZE before shipping
```

## Reviewer guidance
- Ask for EXPLAIN ANALYZE output on production-sized data — that is the evidence.
- An index is not free: weigh write cost and size, and say which queries it serves.
- Flag the missing index at the change that adds the query, not months later.
