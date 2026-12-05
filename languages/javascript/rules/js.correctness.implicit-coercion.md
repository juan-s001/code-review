---
id: js.correctness.implicit-coercion
dimension: D1
default_severity: Minor
applies_to: []
golden: []
---

## Intent
Loose equality and implicit coercion turn a type mistake into a silent wrong answer: '' == 0 is true, null == undefined is true, and '5' + 1 is '51'.

## Detect
== or != (instead of === / !==), truthiness checks on values where 0, '' or NaN are valid, or arithmetic/concatenation on values of mixed or unknown type.

## Bad
```
if (userInput == 0) { /* '' and false also match */ }
const total = price + quantity;  // '5' + 1 === '51' when price is a string
```

## Good
```
if (userInput === 0) { /* only the number 0 matches */ }
const total = Number(price) * quantity;
```

## Reviewer guidance
- Name the concrete coercion that bites, not just 'use ==='.
- This is a Minor by default: raise to Major when the coerced value guards money, access or data loss.
- Let the linter (eqeqeq) own the mechanical cases; flag the ones with real consequence.
