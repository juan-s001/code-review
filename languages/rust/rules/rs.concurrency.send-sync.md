---
id: rs.concurrency.send-sync
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
A type shared across threads that is not Send and Sync (or is Sync only by accident, e.g. through interior mutability without a lock) is a data race the compiler was supposed to prevent.

## Detect
Rc / RefCell / Cell shared across threads, a static holding non-Sync state, or an unsafe impl Send/Sync with no justification.

## Bad
```
static CACHE: Mutex<HashMap<String, Rc<Config>>> = ...;  // Rc is not Send: this cannot cross threads
```

## Good
```
static CACHE: Mutex<HashMap<String, Arc<Config>>> = ...;  // Arc is Send + Sync
```

## Reviewer guidance
- Name the type and the thread boundary it crosses.
- An unsafe impl Send or Sync needs the same SAFETY justification as any unsafe code.
- The compiler error is the friend here: if the code compiles only after an unsafe impl, that is the finding.
