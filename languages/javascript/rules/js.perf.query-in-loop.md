---
id: js.perf.query-in-loop
dimension: D6
default_severity: Major
applies_to: []
golden: [GC-01]
---

## Intent
A database query inside a loop makes latency grow with the number of rows: N orders cause N+1 round-trips.

## Detect
An awaited query (or any DB/HTTP call) inside a for/for...of loop over rows fetched by an earlier query.

## Bad
```
for (const order of orders) {
  order.items = await db.orderItems.findMany({ where: { orderId: order.id } });
}
```

## Good
```
const items = await db.orderItems.findMany({ where: { orderId: { in: orderIds } } });
// group items by orderId in memory, or use the ORM eager-loading option
```

## Reviewer guidance
- Quantify it: 50 orders cause 51 round-trips.
- Promise.all around the loop is not a fix: the query count is unchanged and pool pressure rises.
- Ask whether the outer query needs a limit or pagination as a separate, non-blocking question.
