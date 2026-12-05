---
id: rb.correctness.silent-rescue
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A bare rescue (or rescue Exception) swallows every failure, including the ones that mean data loss, and leaves no trace for anyone to diagnose.

## Detect
A rescue with no exception class, rescue Exception, or a rescue body that is empty or only returns a default.

## Bad
```
begin
  save(order)
rescue
  # silently dropped; nobody knows the order is lost
end
```

## Good
```
begin
  save(order)
rescue ActiveRecord::RecordInvalid => e
  Rails.logger.error("order save failed order=#{order.id} error=#{e.message}")
  raise OrderSaveError, e.message
end
```

## Reviewer guidance
- Ask what the handler is actually protecting against and name that exception.
- If the failure must not fail the request, require a log line with the identifier and the error.
- A rescue that returns nil is a second, hidden failure for the caller — flag both.
