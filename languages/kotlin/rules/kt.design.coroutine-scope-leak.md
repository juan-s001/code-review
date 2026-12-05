---
id: kt.design.coroutine-scope-leak
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
A coroutine launched in GlobalScope (or a scope that outlives its owner) keeps running after the screen, request or job that started it is gone, leaking work and writing to dead state.

## Detect
GlobalScope.launch, a CoroutineScope stored without cancellation, or async work started in a ViewModel/Activity without viewModelScope / lifecycleScope.

## Bad
```
GlobalScope.launch { syncOrders() }  // runs forever; survives the screen that started it
```

## Good
```
viewModelScope.launch { syncOrders() }  // cancelled when the ViewModel is cleared
```

## Reviewer guidance
- Name what outlives what: the scope and the owner that should cancel it.
- Structured concurrency is the fix: the scope belongs to the lifecycle that owns the work.
- Ask for a test that cancels the owner and asserts the work stops.
