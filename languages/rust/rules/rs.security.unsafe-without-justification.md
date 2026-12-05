---
id: rs.security.unsafe-without-justification
dimension: D5
default_severity: Major
applies_to: []
golden: []
---

## Intent
An unsafe block without a written safety justification is an unverified promise: the compiler cannot check it, and the next reader cannot tell whether the invariants actually hold.

## Detect
An unsafe block or unsafe fn with no SAFETY comment explaining the invariants the caller must uphold and why they hold here.

## Bad
```
unsafe { ptr::read(ptr) }  // no comment: what guarantees ptr is valid and aligned?
```

## Good
```
// SAFETY: ptr is non-null, aligned, and points to a live Config;
// the struct is not moved while this reference exists.
unsafe { ptr::read(ptr) }
```

## Reviewer guidance
- Require the comment to state the invariants, not just 'this is safe'.
- Keep unsafe blocks as small as possible: one operation, not a whole function body.
- Raise to Blocker when the unsafe code handles untrusted input or raw network data.
