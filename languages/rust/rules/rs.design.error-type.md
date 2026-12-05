---
id: rs.design.error-type
dimension: D2
default_severity: Minor
applies_to: []
golden: []
---

## Intent
Errors typed as String (or anyhow everywhere) cannot be matched on, so callers cannot distinguish 'not found' from 'permission denied' and handle each correctly.

## Detect
Result<T, String>, Box<dyn Error> at a public boundary, or anyhow::Result used in a library where callers need to branch on the failure kind.

## Bad
```
pub fn load(id: &str) -> Result<User, String> {
  Err("not found".to_string())  // callers can only string-match
}
```

## Good
```
#[derive(Debug, thiserror::Error)]
pub enum LoadError {
  #[error("user {0} not found")]
  NotFound(String),
}
```

## Reviewer guidance
- Libraries should expose a typed error enum (thiserror); applications may use anyhow at the top.
- Ask which failure kinds the caller needs to distinguish — that decides the variants.
- Preserve the source with #[from] so the chain is inspectable.
