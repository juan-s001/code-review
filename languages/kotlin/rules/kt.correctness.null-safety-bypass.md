---
id: kt.correctness.null-safety-bypass
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
The !! operator and unsafe casts throw away Kotlin's null safety at exactly the point where the value is least certain, turning a compile-time guarantee into a runtime crash.

## Detect
!! on a value that can be null, as on a value that has not been checked, or platform types from Java used without a null check.

## Bad
```
val name = user!!.profile!!.name  // one null anywhere crashes the request
```

## Good
```
val name = user?.profile?.name ?: "guest"  // or: requireNotNull(user) with a clear message
```

## Reviewer guidance
- Name which value can be null and where it comes from (often a Java platform type).
- !! is acceptable only with a comment proving the value cannot be null — and a test.
- Prefer ?. with ?:, let, or an early return over a chain of !!.
