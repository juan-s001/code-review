---
id: kt.correctness.equals-hashcode
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
A class that overrides equals without a matching hashCode breaks hash-based collections: equal objects land in different buckets and 'disappear'.

## Detect
A class overriding equals but not hashCode, or using mutable fields in either; a data class with a mutable property used in equality.

## Bad
```
class User(val id: String) {
  override fun equals(other: Any?) = (other as? User)?.id == id
  // no hashCode
}
```

## Good
```
data class User(val id: String)  // equals, hashCode and toString generated consistently
```

## Reviewer guidance
- Prefer a data class when the type is a data carrier — the contract is generated, not hand-written.
- Both methods must use the same fields, and those fields should be immutable.
- Ask for a test: equal objects in a HashSet deduplicate.
