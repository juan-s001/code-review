---
id: ts.types.unchecked-cast
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
An unchecked as cast tells the compiler to trust the author, so a wrong assumption about the shape of data compiles cleanly and fails at runtime.

## Detect
as casts (especially as unknown as T, or as on JSON.parse / API responses / event payloads) with no runtime validation or narrowing.

## Bad
```
const user = JSON.parse(body) as User;  // nothing checks that body is actually a User
user.email.toLowerCase();
```

## Good
```
const parsed: unknown = JSON.parse(body);
if (!isUser(parsed)) throw new Error('invalid user payload');
const user = parsed;  // narrowed, not cast
```

## Reviewer guidance
- A cast is fine when the value is already narrowed and the cast only refines the type.
- Require a type guard or schema validation at every trust boundary (network, storage, IPC).
- as unknown as T is a stronger smell than a plain as: flag it first.
