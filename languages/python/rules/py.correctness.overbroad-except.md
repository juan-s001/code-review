---
id: py.correctness.overbroad-except
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A bare or overbroad except hides real failures — including KeyboardInterrupt and programming errors — and makes the code impossible to debug.

## Detect
An except clause is bare, catches Exception (or BaseException), or swallows the error with pass / a bare return and no logging.

## Bad
```
try:
    process(order)
except Exception:
    pass  # order silently dropped; no log, no metric, no retry
```

## Good
```
try:
    process(order)
except ValidationError as exc:
    logger.warning("invalid order %s: %s", order.id, exc)
    raise OrderProcessingError from exc
```

## Reviewer guidance
- Ask what the handler is actually protecting against and name that exception.
- If the failure must not fail the request, require a log line with the identifier and the error.
- Bare except is a Blocker when it wraps a security or payment path.
