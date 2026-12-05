---
id: cpp.correctness.use-after-free
dimension: D1
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Using memory after it is freed reads or writes whatever now occupies that address — a crash at best, a security hole at worst.

## Detect
A raw pointer used after delete/free, after the owning container was cleared, or after the owning unique_ptr was moved from.

## Bad
```
auto p = std::make_unique<Widget>();
Widget* raw = p.get();
p.reset();
raw->draw();  // use after free
```

## Good
```
auto p = std::make_unique<Widget>();
p->draw();  // keep the owner alive, or pass a reference with a documented lifetime
```

## Reviewer guidance
- Name the free and the later use; the distance between them is the trap.
- Ownership through unique_ptr / shared_ptr with clear transfer is the fix, not a null check after free.
- ASan catches this in tests — require a regression test under ASan.
