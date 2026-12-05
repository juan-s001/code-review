---
id: cs.concurrency.async-void
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
async void cannot be awaited, so its exceptions crash the process and its caller cannot know when it finishes — or whether it failed.

## Detect
An async void method that is not an event handler.

## Bad
```
public async void SaveOrderAsync(Order o) {
  await _repo.SaveAsync(o);  // exceptions here crash the process
}
```

## Good
```
public async Task SaveOrderAsync(Order o) {
  await _repo.SaveAsync(o);
}
```

## Reviewer guidance
- async void is correct only for event handlers, where the signature is forced.
- Name the crash: an exception in an async void method is unobserved and fatal.
- Check the callers: anything awaiting this method is awaiting nothing.
