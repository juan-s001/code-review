---
id: py.reliability.missing-context-manager
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
Files, connections, locks and transactions opened without a context manager leak on the exception path, because the cleanup line after the risky call never runs.

## Detect
open(), a DB connection/cursor, a lock acquire, or a transaction begun with an explicit close/commit/rollback that is not in a with block or a try/finally.

## Bad
```
f = open(path)
data = f.read()  # if read() raises, the file is never closed
f.close()
```

## Good
```
with open(path) as f:
    data = f.read()  # closed on every path, including exceptions
```

## Reviewer guidance
- Ask what happens on the exception path, not the happy path.
- The same applies to locks (deadlock) and transactions (held locks, partial writes).
- Prefer the context manager over try/finally; it is shorter and cannot be forgotten.
