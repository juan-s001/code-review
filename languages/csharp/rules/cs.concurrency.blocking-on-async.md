---
id: cs.concurrency.blocking-on-async
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
Blocking on an async call (.Result, .Wait, GetAwaiter().GetResult()) can deadlock when the continuation needs the thread that is blocked waiting for it.

## Detect
A .Result / .Wait() / GetAwaiter().GetResult() call on a Task, especially in ASP.NET or UI code with a synchronization context.

## Bad
```
var user = _repo.GetUserAsync(id).Result;  // deadlocks under a sync context
```

## Good
```
var user = await _repo.GetUserAsync(id);  // async all the way up
```

## Reviewer guidance
- Name the deadlock: which thread waits, which continuation needs it.
- The fix is async all the way up; ConfigureAwait(false) is a mitigation, not a fix, in app code.
- In library code, prefer ConfigureAwait(false) so callers are not bound to a context.
