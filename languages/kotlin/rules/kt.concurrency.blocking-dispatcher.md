---
id: kt.concurrency.blocking-dispatcher
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
Blocking I/O or a sleep on a coroutine dispatcher built for CPU work starves every coroutine sharing that dispatcher.

## Detect
Thread.sleep, a blocking JDBC/HTTP call, or a synchronized block inside a coroutine running on Dispatchers.Default or Dispatchers.Main with no withContext(Dispatchers.IO).

## Bad
```
suspend fun load(id: String): User = withContext(Dispatchers.Default) {
  Thread.sleep(1000)  // blocks a Default worker
  jdbc.query(id)
}
```

## Good
```
suspend fun load(id: String): User = withContext(Dispatchers.IO) {
  jdbc.query(id)  // blocking work belongs on IO
}
```

## Reviewer guidance
- Name the dispatcher and who else shares it.
- For genuinely suspending work, prefer a suspending client over withContext(IO).
- runBlocking in production code is the same smell at a larger scale.
