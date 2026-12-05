---
id: ts.correctness.await-in-foreach
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
await inside forEach does not do what it looks like: forEach ignores the returned promises, so the loop finishes before the work does and errors escape.

## Detect
await used inside an Array.forEach (or .map without Promise.all / without returning the promise) in TypeScript code.

## Bad
```
items.forEach(async (item) => {
  await save(item);  // runs unawaited; the function returns early
});
```

## Good
```
for (const item of items) {
  await save(item);
}
// or: await Promise.all(items.map((item) => save(item)));
```

## Reviewer guidance
- State the consequence: the enclosing function returns before the work finishes.
- Note that TypeScript's types do not catch this — forEach returns void by design.
- The sequential for...of and the concurrent Promise.all are both valid; the choice depends on ordering and load.
