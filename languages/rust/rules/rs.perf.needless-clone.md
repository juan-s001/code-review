---
id: rs.perf.needless-clone
dimension: D6
default_severity: Minor
applies_to: []
golden: []
---

## Intent
A needless clone copies data that a borrow would have served, paying allocation and copy cost on every call for no benefit.

## Detect
clone() on a value that is only read afterwards, to_string() on a &str that is never mutated, or cloning a large struct to pass it by value into a read-only function.

## Bad
```
fn greet(name: String) { println!("{name}") }
greet(user.name.clone());  // the clone is never needed
```

## Good
```
fn greet(name: &str) { println!("{name}") }
greet(&user.name);
```

## Reviewer guidance
- Show that the clone is unused for mutation — that is the evidence.
- Cloning to satisfy a lifetime or to move data into another thread is legitimate; say so when it is.
- clippy::redundant_clone enforces the mechanical cases.
