---
id: go.perf.defer-in-loop
dimension: D6
default_severity: Minor
applies_to: []
golden: []
---

## Intent
defer inside a loop does not run until the enclosing function returns, so resources accumulate for the whole loop instead of being released per iteration.

## Detect
A defer inside a for loop, especially defer f.Close() / defer mu.Unlock() / defer resp.Body.Close() per iteration.

## Bad
```
for _, path := range paths {
  f, _ := os.Open(path)
  defer f.Close()  // all files stay open until the function returns
  process(f)
}
```

## Good
```
for _, path := range paths {
  func() {
    f, err := os.Open(path)
    if err != nil { return }
    defer f.Close()
    process(f)
  }()
}
```

## Reviewer guidance
- Quantify it when you can: N iterations hold N handles at once.
- Extracting the body into a helper is the usual fix; it also makes the per-iteration error handling explicit.
- Raise to Major when the loop is unbounded or the resource is a connection.
