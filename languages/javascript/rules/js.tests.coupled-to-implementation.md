---
id: js.tests.coupled-to-implementation
dimension: D4
default_severity: Minor
applies_to: []
golden: [GC-05]
---

## Intent
A test that asserts on a private helper call passes with a wrong result and fails on a harmless rename, so it guards the implementation instead of the behavior.

## Detect
A test that spies on a private/internal function and asserts it was called, without asserting on the returned value or observable outcome.

## Bad
```
const spy = jest.spyOn(cart, '_applyTaxHelper');
cart.calculateTotal([{ price: 100 }]);
expect(spy).toHaveBeenCalledTimes(1);  // passes even if the total is wrong
```

## Good
```
const total = cart.calculateTotal([{ price: 100 }]);
expect(total).toBe(108.25);  // 8.25% tax, plus an empty-cart case
```

## Reviewer guidance
- Assert on observable behavior: the returned value, the response, the side effect at a boundary.
- Spying on an external boundary (e.g. the mailer) is appropriate and must not be flagged.
- Never state a blanket rule such as 'never use spies'.
