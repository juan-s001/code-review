---
id: py.perf.n-plus-one-orm
dimension: D6
default_severity: Major
applies_to: [django, flask, fastapi]
golden: []
---

## Intent
Fetching related objects one query at a time inside a loop makes latency grow with the number of rows: N rows cause N+1 round-trips.

## Detect
A loop over ORM objects that touches a related attribute or runs a per-row query, with no select_related / joinedload / prefetch_related on the original query.

## Bad
```
for order in Order.objects.all():
    print(order.customer.name)  # one query per order
```

## Good
```
for order in Order.objects.select_related("customer").all():
    print(order.customer.name)  # one query total
```

## Reviewer guidance
- Quantify it: 50 orders cause 51 round-trips.
- The fix is eager loading or one batched query grouped in memory, not Promise-style concurrency.
- Ask whether the outer query needs a limit or pagination as a separate question.
