---
id: java.correctness.null-optional-misuse
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
Nulls and Optional are two different contracts, and mixing them — returning null from an Optional method, or calling Optional.get() without a check — turns a compile-time signal into a runtime NullPointerException.

## Detect
Optional.get() without isPresent(), Optional.of() on a possibly-null value, a method returning Optional that can return null, or null checks scattered where Optional should carry the absence.

## Bad
```
Optional<User> user = repo.find(id);
return user.get().getName();  // throws when absent
```

## Good
```
return repo.find(id).map(User::getName).orElse("guest");  // or: orElseThrow(() -> new NotFoundException(id))
```

## Reviewer guidance
- Optional.ofNullable is the fix for a possibly-null value; Optional.of is for values known non-null.
- Never use Optional as a field type or a method parameter — it is a return-type contract.
- Raise to Blocker when the NPE is on an auth or payment path.
