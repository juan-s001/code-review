---
id: rb.perf.n-plus-one
dimension: D6
default_severity: Major
applies_to: [rails]
golden: []
---

## Intent
Touching an association inside a loop fires one query per row, so latency grows with the result size.

## Detect
A loop over ActiveRecord objects that touches an association with no includes / preload / eager_load on the original query.

## Bad
```
orders.each { |o| puts o.customer.name }  # one query per order
```

## Good
```
Order.includes(:customer).each { |o| puts o.customer.name }  # one query total
```

## Reviewer guidance
- Quantify it: 50 orders cause 51 round-trips.
- Bullet in development catches this mechanically; flag the cases with production consequence.
- Ask whether the outer query needs a limit or pagination as a separate question.
