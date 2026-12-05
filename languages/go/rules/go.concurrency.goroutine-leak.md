---
id: go.concurrency.goroutine-leak
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
A goroutine that never exits — because its context is never cancelled or its channel never closes — accumulates forever and slowly exhausts memory and scheduler time.

## Detect
go func with no select on ctx.Done(), a ticker/timer never stopped, or a channel send/receive with no cancellation path.

## Bad
```
go func() {
  for {
    <-ticker.C
    poll()  // runs forever, even after the server shuts down
  }
}()
```

## Good
```
go func(ctx context.Context) {
  defer ticker.Stop()
  for {
    select {
    case <-ctx.Done():
      return
    case <-ticker.C:
      poll()
    }
  }
}(ctx)
```

## Reviewer guidance
- Name the leak: what keeps the goroutine alive and what should stop it.
- Every goroutine needs an owner and a shutdown path — usually the caller's context.
- Ask for a test that cancels the context and asserts the goroutine exits.
