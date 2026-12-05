---
id: go.design.error-wrapping
dimension: D2
default_severity: Minor
applies_to: []
golden: []
---

## Intent
An error returned without context — which call failed, on what input — forces the next reader to guess where the failure came from.

## Detect
A bare return err from a helper, or fmt.Errorf without %w, so the caller cannot inspect the cause and the log has no location.

## Bad
```
if err != nil {
  return err  // which of the five calls above failed?
}
```

## Good
```
if err != nil {
  return fmt.Errorf("load user %s: %w", userID, err)
}
```

## Reviewer guidance
- Wrap at the boundary where context is known, not at every level.
- Use %w so callers can errors.Is / errors.As; %v severs the chain.
- Sentinel errors deserve errors.Is checks, not string comparison.
