---
id: go.reliability.swallowed-error
dimension: D7
default_severity: Major
applies_to: []
golden: [GC-04]
---

## Intent
A failed call that returns silently with no log, metric or signal makes the failure undetectable: the system is out of sync and nobody can tell.

## Detect
An err != nil branch that returns, continues or breaks with no log, no metric and no propagation — especially around external calls.

## Bad
```
func syncProfileToCRM(userID string) {
  err := crmClient.UpdateUser(userID)
  if err != nil {
    // TODO: handle later
    return
  }
}
```

## Good
```
func syncProfileToCRM(userID string) error {
  if err := crmClient.UpdateUser(userID); err != nil {
    log.Printf("crm sync failed user=%s err=%v", userID, err)
    metrics.Inc("crm_sync_failures")
    return fmt.Errorf("crm sync: %w", err)
  }
  return nil
}
```

## Reviewer guidance
- Offer both options: return the error, or log it with the user ID and increment a failure counter.
- Never insist the main request must fail — that is a product decision.
- Never suggest panic or log.Fatal for a recoverable failure, and never log the full payload.
