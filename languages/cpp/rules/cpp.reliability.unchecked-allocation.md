---
id: cpp.reliability.unchecked-allocation
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
An allocation that can fail (or a new that throws) with no handling turns a recoverable out-of-memory condition into a crash — or, with nothrow, a null dereference.

## Detect
malloc/calloc/realloc or new (std::nothrow) whose return is used without a null check, or new whose bad_alloc is uncaught in a context that must not crash.

## Bad
```
char* buf = (char*)malloc(n);
memcpy(buf, src, n);  // buf may be NULL
```

## Good
```
char* buf = (char*)malloc(n);
if (!buf) return std::unexpected(AllocError::OutOfMemory);
// or: use std::vector, which throws bad_alloc and is RAII-managed
```

## Reviewer guidance
- Name the allocation size source: if n comes from input, the failure is reachable.
- Prefer std::vector / std::string over manual allocation.
- In no-throw contexts, the null check is mandatory, not optional.
