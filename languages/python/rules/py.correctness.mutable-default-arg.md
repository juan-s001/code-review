---
id: py.correctness.mutable-default-arg
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
A mutable default argument is created once at function definition time and shared across every call, so callers silently accumulate state.

## Detect
A function signature has a list, dict, set or other mutable object as a default value.

## Bad
```
def add_item(item, items=[]):
    items.append(item)
    return items  # second call sees the first call's items
```

## Good
```
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```

## Reviewer guidance
- Name the shared-state consequence, not just the idiom.
- The same trap applies to mutable class attributes used as per-instance state.
- Ask for a regression test calling the function twice.
