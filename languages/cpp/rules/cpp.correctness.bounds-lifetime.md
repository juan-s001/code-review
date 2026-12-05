---
id: cpp.correctness.bounds-lifetime
dimension: D1
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Out-of-bounds access and dangling references are memory corruption: the program reads or writes memory it does not own, and the failure may surface far from the cause.

## Detect
Raw indexing without a bounds check, a pointer or reference to a local that has gone out of scope, or an iterator/pointer used after the container was modified.

## Bad
```
int get(const std::vector<int>& v, size_t i) { return v[i]; }  // no check; i >= size() is UB
int& ref = *vec.begin(); vec.push_back(99); use(ref);  // ref may dangle after reallocation
```

## Good
```
int get(const std::vector<int>& v, size_t i) {
  if (i >= v.size()) throw std::out_of_range("index");
  return v[i];
}
// or: v.at(i), which checks for you
```

## Reviewer guidance
- Name the input that goes out of bounds and what memory it touches.
- Require ASan/UBSan evidence in CI for any change touching raw indexing or pointer arithmetic.
- Prefer .at(), ranges, or iterators over raw indexing.
