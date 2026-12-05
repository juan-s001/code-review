---
id: java.correctness.equals-hashcode
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
An equals without a matching hashCode (or vice versa) breaks the contract every hash-based collection depends on: equal objects land in different buckets and 'disappear' from HashMaps and HashSets.

## Detect
A class that overrides equals but not hashCode, overrides one inconsistently with the other, or uses mutable fields in either.

## Bad
```
@Override public boolean equals(Object o) { return id.equals(((User) o).id); }
// no hashCode: equal users hash differently
```

## Good
```
@Override public boolean equals(Object o) {
  if (!(o instanceof User u)) return false;
  return id.equals(u.id);
}
@Override public int hashCode() { return Objects.hash(id); }
```

## Reviewer guidance
- Both methods must use the same fields, and those fields should be effectively immutable.
- Records solve this by construction — suggest one when the class is a data carrier.
- Ask for a test: equal objects in a HashSet deduplicate.
