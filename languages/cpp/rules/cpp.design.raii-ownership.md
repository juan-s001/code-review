---
id: cpp.design.raii-ownership
dimension: D2
default_severity: Major
applies_to: []
golden: []
---

## Intent
Manual new/delete ownership is a leak waiting for an exception: any early return or throw between the two skips the delete.

## Detect
A raw new without a matching delete on every path, a class that manages a resource without a destructor/copy/move discipline, or new/delete used where a smart pointer fits.

## Bad
```
Widget* w = new Widget();
load(w);  // if load() throws, w leaks
delete w;
```

## Good
```
auto w = std::make_unique<Widget>();
load(w.get());  // freed on every path, including exceptions
```

## Reviewer guidance
- Ask what happens on the exception path between new and delete.
- A class that owns a resource needs the rule of five (or =delete the copies).
- Prefer make_unique / make_shared over raw new.
