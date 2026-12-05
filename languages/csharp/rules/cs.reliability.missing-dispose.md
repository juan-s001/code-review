---
id: cs.reliability.missing-dispose
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
An IDisposable that is never disposed leaks its handle, connection or unmanaged resource until the finalizer runs — if it ever does.

## Detect
A Stream, DbConnection, HttpClient (per-request), or any IDisposable created without a using declaration/statement or an explicit Dispose on every path.

## Bad
```
var stream = File.OpenRead(path);
var data = Read(stream);  // if Read throws, the handle leaks
stream.Dispose();
```

## Good
```
using var stream = File.OpenRead(path);
var data = Read(stream);  // disposed on every path
```

## Reviewer guidance
- Ask what happens on the exception path, not the happy path.
- A per-request HttpClient is a second-order leak: use IHttpClientFactory instead.
- A class that owns an IDisposable must itself be IDisposable.
