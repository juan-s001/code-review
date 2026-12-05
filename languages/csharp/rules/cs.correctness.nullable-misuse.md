---
id: cs.correctness.nullable-misuse
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
The null-forgiving operator (!) and unguarded dereferences of nullable references reintroduce the NullReferenceException that nullable reference types were meant to eliminate.

## Detect
! on a value that can be null, a nullable reference dereferenced without a check, or a method that returns null where the signature promises non-null.

## Bad
```
string name = user!.Profile!.Name;  // one null anywhere throws
```

## Good
```
string name = user?.Profile?.Name ?? "guest";
```

## Reviewer guidance
- Name which value can be null and where it comes from.
- ! is acceptable only with a comment proving the value cannot be null — and a test.
- Enable <Nullable>enable</Nullable> and treat its warnings as errors in new code.
