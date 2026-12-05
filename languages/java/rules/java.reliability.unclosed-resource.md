---
id: java.reliability.unclosed-resource
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A resource that is not closed on the exception path leaks file handles, sockets or connections until the pool or the process runs out.

## Detect
A Closeable/AutoCloseable (stream, reader, connection, statement) opened without try-with-resources or a finally close.

## Bad
```
BufferedReader reader = new BufferedReader(new FileReader(path));
String line = reader.readLine();  // if readLine() throws, the handle leaks
```

## Good
```
try (BufferedReader reader = new BufferedReader(new FileReader(path))) {
    String line = reader.readLine();
}  // closed on every path
```

## Reviewer guidance
- Ask what happens on the exception path, not the happy path.
- The same applies to JDBC connections and statements: one leaked connection per request exhausts the pool.
- SpotBugs (OBL_UNSATISFIED_OBLIGATION) catches the mechanical cases; flag the ones with real consequence.
