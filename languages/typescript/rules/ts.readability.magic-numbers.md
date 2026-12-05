---
id: ts.readability.magic-numbers
dimension: D3
default_severity: Minor
applies_to: []
golden: [GC-03]
---

## Intent
A bare numeric literal hides a business meaning, so the next reader has to dig into the schema to learn what the code does — and a rewrite can silently change the rule.

## Detect
Numeric literals (status codes, thresholds, counts) used directly in conditions, with no named constant or enum.

## Bad
```
if (user.status === 2) {
  if (user.loginCount > 5 && user.role !== 'guest') return true;
}
```

## Good
```
const ACCOUNT_ACTIVE = 2;
const MIN_LOGINS_FOR_BETA = 5;
function canAccessFeature(user: User): boolean {
  return user.status === ACCOUNT_ACTIVE && user.role !== 'guest' && user.loginCount > MIN_LOGINS_FOR_BETA;
}
```

## Reviewer guidance
- This is readability only: never label it blocking or Major.
- Any proposed rewrite must preserve behavior exactly — including the guest check and > (not >=).
- One finding per rule, not one per literal.
