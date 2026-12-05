---
id: go.concurrency.data-race
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
Two goroutines touching the same variable without synchronization is a data race: the result depends on scheduling, and go test -race is the only reliable witness.

## Detect
A shared variable, map or slice written from one goroutine and read or written from another with no mutex, channel, atomic or sync.Map.

## Bad
```
count++  // in a handler, while another goroutine reads count
```

## Good
```
var mu sync.Mutex
mu.Lock()
count++
mu.Unlock()
// or: send the update over a channel, or use atomic.AddInt64
```

## Reviewer guidance
- Name the two goroutines and the shared variable.
- Require go test -race evidence: a race the test suite does not catch is still a race.
- Maps are the classic case: concurrent map writes crash the process outright.
