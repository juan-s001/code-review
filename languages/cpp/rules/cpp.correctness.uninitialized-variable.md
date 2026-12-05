---
id: cpp.correctness.uninitialized-variable
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
Reading an uninitialized variable is undefined behavior: the value is whatever happened to be in that memory, and the bug vanishes under a debugger.

## Detect
A variable declared without an initializer and read before assignment, especially in a branch where one path assigns and another does not.

## Bad
```
int result;
if (ok) result = compute();
return result;  // garbage when !ok
```

## Good
```
int result = 0;
if (ok) result = compute();
return result;
```

## Reviewer guidance
- Name the path that skips the assignment.
- Initialize at declaration; the compiler warning (-Wmaybe-uninitialized) is the backstop.
- Prefer returning early or using std::optional for 'no value yet'.
