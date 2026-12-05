---
id: rs.reliability.unwrap-on-recoverable
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
unwrap or expect on a recoverable path turns an ordinary failure — bad input, a missing file, a network error — into a panic that kills the whole process or thread.

## Detect
unwrap() / expect() / [index] on a Result or Option that can fail in normal operation, outside of tests and provably-invariant code.

## Bad
```
let config: Config = serde_json::from_str(&raw).unwrap();  // one bad config file panics the server
```

## Good
```
let config: Config = serde_json::from_str(&raw)
  .map_err(|e| anyhow!("invalid config: {e}"))?;
```

## Reviewer guidance
- Ask what input makes it fail, and what the user sees when it panics.
- unwrap in tests is fine; unwrap in library or server code needs a proof in a comment.
- The fix is ? with context, or a match that handles the failure explicitly.
