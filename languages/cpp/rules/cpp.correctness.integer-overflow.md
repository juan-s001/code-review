---
id: cpp.correctness.integer-overflow
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
Signed integer overflow is undefined behavior: the compiler may assume it never happens and optimize the check itself away.

## Detect
Arithmetic on a signed integer that can overflow (especially a size or length computed from input), or a cast that narrows a value without a range check.

## Bad
```
int total = price * quantity;  // overflow wraps or, for signed int, is UB
if (total < 0) { /* never reliably reached */ }
```

## Good
```
if (quantity > std::numeric_limits<int>::max() / price) throw std::overflow_error("total");
int total = price * quantity;
```

## Reviewer guidance
- Name the input values that overflow and what the compiler may do with the UB.
- Use unsigned or wider types where the domain is non-negative, and checked arithmetic where it is not.
- UBSan in CI is the backstop — require it for arithmetic on untrusted sizes.
