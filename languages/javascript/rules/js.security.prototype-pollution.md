---
id: js.security.prototype-pollution
dimension: D5
default_severity: Major
applies_to: []
golden: []
---

## Intent
Merging untrusted JSON into an object with a deep-merge helper lets an attacker set __proto__ and pollute every object in the process.

## Detect
A recursive merge/extend/assign of request data, config or query parameters without blocking __proto__, constructor and prototype keys.

## Bad
```
_.merge(config, JSON.parse(req.body.settings));  // {"__proto__": {"isAdmin": true}} pollutes all objects
```

## Good
```
const clean = JSON.parse(req.body.settings, (k, v) => (k === '__proto__' || k === 'constructor' ? undefined : v));
Object.freeze(Object.prototype);  // defense in depth, not a substitute
```

## Reviewer guidance
- Name the payload shape: a __proto__ key in the merged JSON.
- The fix is to reject or strip the dangerous keys, or to merge into a null-prototype object.
- Raise to Blocker when the polluted property gates authorization or a security decision.
