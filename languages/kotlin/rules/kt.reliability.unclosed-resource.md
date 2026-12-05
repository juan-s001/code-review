---
id: kt.reliability.unclosed-resource
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A resource that is not closed on the exception path leaks handles or connections until the pool or the process runs out.

## Detect
A Closeable opened without .use { } or a try/finally close.

## Bad
```
val reader = File(path).bufferedReader()
val line = reader.readLine()  // if readLine() throws, the handle leaks
reader.close()
```

## Good
```
File(path).bufferedReader().use { reader ->
  val line = reader.readLine()
}  // closed on every path
```

## Reviewer guidance
- Ask what happens on the exception path, not the happy path.
- The same applies to JDBC connections and statements.
- .use is the idiomatic fix; prefer it over try/finally.
