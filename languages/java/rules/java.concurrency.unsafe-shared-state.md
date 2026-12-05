---
id: java.concurrency.unsafe-shared-state
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
Mutable state shared across threads without synchronization or a safe publication path is a data race: updates vanish, readers see half-written objects, and the failure is timing-dependent.

## Detect
A mutable field, collection or cache written from multiple threads (or a servlet/controller field) with no synchronized, volatile, lock, or concurrent collection.

## Bad
```
private List<Order> recent = new ArrayList<>();  // shared across requests in a singleton controller
public void add(Order o) { recent.add(o); }
```

## Good
```
private final List<Order> recent = new CopyOnWriteArrayList<>();
// or: confine the state to the request, or guard it with a lock
```

## Reviewer guidance
- Name the race: which two threads, which field, what goes wrong.
- Servlet/controller fields are shared by definition — state belongs in the request or in a thread-safe store.
- Check-then-act (contains then add) needs atomicity, not just a thread-safe collection.
