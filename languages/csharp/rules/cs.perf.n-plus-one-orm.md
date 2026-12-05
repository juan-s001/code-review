---
id: cs.perf.n-plus-one-orm
dimension: D6
default_severity: Major
applies_to: [entity-framework]
golden: []
---

## Intent
Accessing a navigation property inside a loop fires one query per row, so latency grows with the result size.

## Detect
A loop over EF entities that touches a navigation property with no Include / ThenInclude or projection on the original query.

## Bad
```
foreach (var o in orders) {
  Console.WriteLine(o.Customer.Name);  // one query per order
}
```

## Good
```
var orders = await _db.Orders.Include(o => o.Customer).ToListAsync();  // one query total
```

## Reviewer guidance
- Quantify it: 50 orders cause 51 round-trips.
- The fix is Include, a projection with Select, or a batched query — not parallel loops.
- Ask whether the outer query needs paging as a separate question.
