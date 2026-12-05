---
id: rs.correctness.panic-in-library
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
A library that panics on user-controlled input takes the choice away from its caller: the application cannot recover, log, or degrade gracefully.

## Detect
panic!, assert! on input-derived values, or indexing/unwrap on user data inside library (non-binary) code.

## Bad
```
pub fn parse(input: &str) -> u32 {
  input.parse().unwrap()  // a bad string panics the caller
}
```

## Good
```
pub fn parse(input: &str) -> Result<u32, ParseError> {
  input.parse().map_err(ParseError::from)
}
```

## Reviewer guidance
- Libraries return Results; binaries may panic at the top level.
- assert! is for invariants the author can prove, not for input validation.
- Ask for a test with the bad input asserting an Err, not a panic.
