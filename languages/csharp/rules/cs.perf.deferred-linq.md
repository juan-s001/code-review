---
id: cs.perf.deferred-linq
dimension: D6
default_severity: Major
applies_to: []
golden: []
---

## Intent
A deferred LINQ query re-executes every time it is enumerated, so a query written once can hit the database many times — and a query enumerated after the DbContext is disposed throws.

## Detect
An IEnumerable/IQueryable stored and enumerated more than once, counted then iterated, or returned from a method whose DbContext is disposed before enumeration.

## Bad
```
var orders = _db.Orders.Where(o => o.UserId == id);
var count = orders.Count();
foreach (var o in orders) { /* second query */ }
```

## Good
```
var orders = await _db.Orders.Where(o => o.UserId == id).ToListAsync();
var count = orders.Count;  // one query, materialized once
```

## Reviewer guidance
- Name the two enumerations and the query each one runs.
- Materialize with ToListAsync/ToArrayAsync at the boundary where the data is needed.
- A query returned across a DbContext lifetime boundary is a Blocker, not a Major.
