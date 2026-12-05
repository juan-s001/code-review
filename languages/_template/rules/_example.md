---
id: <lang>.<area>.<slug>
dimension: D5
default_severity: Major
applies_to: []
golden: []
---

## Intent
One or two sentences: what the rule protects and why it matters. Name the user, production or maintainer impact.

## Detect
How to recognize the pattern in code: the construct, the call, the missing check. Be specific enough that two reviewers would flag the same code.

## Bad
```
// The smallest code snippet that shows the problem.
```

## Good
```
// The smallest code snippet that shows the fix.
```

## Reviewer guidance
- Name the consequence in numbers or a concrete scenario where possible.
- State the fix or the options; never just name the problem.
- Note the edge cases: when the pattern is acceptable, and what would change the severity.
- If this rule lowers a core severity, add a `## Justification` section below explaining why. Never lower a security or data-loss severity.
