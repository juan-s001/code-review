---
id: go.correctness.ignored-error
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
Assigning an error to _ (or never checking it) means the operation may have failed and the code proceeds as if it succeeded, often with a zero value.

## Detect
err assigned to _, a call whose error return is dropped, or a function whose error is never inspected.

## Bad
```
data, _ := os.ReadFile(path)
process(data)  // data may be nil because the read failed
```

## Good
```
data, err := os.ReadFile(path)
if err != nil {
  return fmt.Errorf("read %s: %w", path, err)
}
process(data)
```

## Reviewer guidance
- Name what the zero value does downstream when the call fails.
- The only acceptable _ is when the error is provably impossible — and the proof belongs in a comment.
- errcheck / staticcheck enforce this mechanically; flag the cases with real consequence.
