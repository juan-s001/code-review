---
id: rb.design.metaprogramming-hidden-flow
dimension: D2
default_severity: Major
applies_to: []
golden: []
---

## Intent
Metaprogramming that defines methods, routes or callbacks at runtime hides control flow from every reader and every static check: the code that runs is not the code on the page.

## Detect
define_method / method_missing / send with computed names, eval'd code, or callbacks registered by metaprogramming, where a plain method would do.

## Bad
```
ATTRS.each { |a| define_method(a) { instance_variable_get("@#{a}") } }  # grep cannot find these methods
```

## Good
```
attr_reader :name, :email  # or an explicit method per attribute
```

## Reviewer guidance
- Ask whether a plain method, a constant, or a data-driven table would do the same job.
- method_missing must always be paired with respond_to_missing?, and both need tests.
- Raise the severity when the metaprogrammed code handles auth, money, or user input.
