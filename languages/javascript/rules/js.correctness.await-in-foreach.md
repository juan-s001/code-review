---
id: js.correctness.await-in-foreach
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
await inside forEach does not do what it looks like: forEach ignores the returned promises, so the loop finishes before the work does and errors escape.

## Detect
await used inside an Array.forEach (or .map without Promise.all / without returning the promise).

## Bad
```
items.forEach(async (item) => {
  await save(item);  // runs unawaited; errors are unhandled, order is not guaranteed
});
```

## Good
```
for (const item of items) {
  await save(item);  // sequential, awaited
}
// or: await Promise.all(items.map((item) => save(item)));  // concurrent, awaited
```

## Reviewer guidance
- State the consequence: the enclosing function returns before the work finishes.
- The sequential for...of and the concurrent Promise.all are both valid; the choice depends on ordering and load.
- Flag .map without Promise.all the same way when the promises are dropped.
