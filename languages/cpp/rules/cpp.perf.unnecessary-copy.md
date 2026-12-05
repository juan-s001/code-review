---
id: cpp.perf.unnecessary-copy
dimension: D6
default_severity: Minor
applies_to: []
golden: []
---

## Intent
Passing a large object by value copies it on every call, paying allocation and copy cost for data the function only reads.

## Detect
A function parameter of a large type (std::string, std::vector, a struct) taken by value and only read, or a return that copies when a move would do.

## Bad
```
void log(std::string message) { std::cout << message; }  // copies the string on every call
```

## Good
```
void log(const std::string& message) { std::cout << message; }
```

## Reviewer guidance
- Show that the function only reads the value — that is the evidence.
- Small trivially-copyable types are fine by value; the rule is about large or allocating types.
- Check the loop: a copy inside a hot loop is Major, not Minor.
