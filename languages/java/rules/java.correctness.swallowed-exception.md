---
id: java.correctness.swallowed-exception
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
An empty catch block deletes the only evidence that something failed, so the system keeps running in a state nobody can diagnose.

## Detect
A catch block that is empty, logs at debug only, or returns a default with no signal — especially around I/O, parsing, or external calls.

## Bad
```
try {
  save(order);
} catch (IOException e) {
  // TODO: handle later
}  // the order is lost and nobody knows
```

## Good
```
try {
  save(order);
} catch (IOException e) {
  log.error("order save failed", kv("orderId", order.id()), e);
  throw new OrderSaveException(e);
}
```

## Reviewer guidance
- If the failure must not fail the request, require a log line with the identifier and the error.
- A TODO with no linked issue is a second, Minor finding — do not merge the two.
- Raise to Blocker when the swallowed failure is on a payment or data-loss path.
