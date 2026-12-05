---
id: go.correctness.nil-interface
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
A typed nil inside an interface is not nil: the interface holds a type descriptor, so the nil check passes and the next method call panics.

## Detect
Returning a typed nil pointer as an error or interface value, or comparing an interface to nil after assigning a typed nil to it.

## Bad
```
func load() error {
  var e *LoadError  // nil
  return e  // interface is non-nil: type *LoadError, value nil
}
if err := load(); err != nil { /* always true, and err.Error() panics */ }
```

## Good
```
func load() error {
  var e *LoadError
  if e == nil {
    return nil  // untyped nil: the interface really is nil
  }
  return e
}
```

## Reviewer guidance
- Explain the mechanism in one line: the interface carries a type, so it is non-nil.
- The fix is to return an untyped nil, or to check the concrete value before returning.
- Ask for a test that exercises the success path and asserts err == nil.
