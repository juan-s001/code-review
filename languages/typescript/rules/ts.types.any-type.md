---
id: ts.types.any-type
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
any switches the type checker off for that value, so every mistake it would have caught — a renamed field, a wrong type — becomes a runtime error instead.

## Detect
Explicit any annotations, implicit any from untyped parameters, or any leaking out of a function boundary into callers.

## Bad
```
function loadUser(id: string): any {
  return JSON.parse(raw);  // callers get no checking at all
}
```

## Good
```
function loadUser(id: string): User {
  return UserSchema.parse(JSON.parse(raw));  // unknown validated at the boundary
}
```

## Reviewer guidance
- unknown plus a runtime check (a schema or a type guard) is the fix, not a cast.
- any inside a test or a one-off script is a Nit; any at a public boundary is Major.
- Count how far the any spreads: one any that infects ten call sites is worse than one local any.
