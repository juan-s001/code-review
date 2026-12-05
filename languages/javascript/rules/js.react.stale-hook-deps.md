---
id: js.react.stale-hook-deps
dimension: D1
default_severity: Major
applies_to: [react]
golden: []
---

## Intent
A stale hook dependency makes an effect or callback close over old state, so the UI silently shows yesterday's data or acts on a stale value.

## Detect
A useEffect / useCallback / useMemo whose dependency array omits a value used inside it, or a dependency array that is empty while the body reads changing props/state.

## Bad
```
useEffect(() => {
  fetchResults(query);  // query changes, but the effect never re-runs
}, []);
```

## Good
```
useEffect(() => {
  fetchResults(query);
}, [query]);  // or move fetchResults inside the effect and list its deps
```

## Reviewer guidance
- Let the exhaustive-deps lint rule own the mechanical cases; flag the ones with user-visible consequence.
- Ask what the user sees when the value goes stale — that is the impact to state.
- An empty array is correct only when the effect genuinely reads nothing that changes.
