---
id: js.reliability.unhandled-rejection
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A promise with no rejection handler fails silently or crashes the process, and the failure is invisible until a user reports it.

## Detect
A floating promise (no await, no .catch, no return), a fire-and-forget async call in an event handler, or a Promise.all with no error handling.

## Bad
```
saveOrder(order);  // rejected promise is unhandled; the order is lost silently
process.on('unhandledRejection', () => {});  // swallowing it is worse
```

## Good
```
await saveOrder(order);
// or, if the caller must not wait:
saveOrder(order).catch((err) => logger.error('order save failed', { orderId: order.id, err }));
```

## Reviewer guidance
- Every floating promise needs an owner: await it, return it, or catch it with a log.
- Ask whether the caller should fail, retry, or queue — that is a product decision, present the options.
- An empty unhandledRejection handler is a finding, not a fix.
