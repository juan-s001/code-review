---
id: js.correctness.webhook-event-shape
dimension: D1
default_severity: Major
applies_to: [express]
golden: [GC-06]
---

## Intent
A webhook parser that assumes every event carries the same fields throws on other event types, returns an error, and triggers repeated delivery.

## Detect
Code that reads nested fields such as data.object.customer or data.object.amount_paid with no check on the event type and no handling for unknown types.

## Bad
```
const amount = event.data.object.amount_paid;  // throws for event types without amount_paid
```

## Good
```
if (event.type !== 'payment_intent.succeeded') return;  // ignore or log unknown types
const amount = event.data.object.amount_paid ?? 0;
```

## Reviewer guidance
- Unknown event types must be handled safely: ignore, log, or route explicitly — never throw.
- Ask for a test with an unexpected event type.
- Keep the praise for good structure separate: it never softens a blocking defect.
