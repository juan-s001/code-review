---
id: rs.concurrency.blocking-in-async
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
A blocking call inside an async task stalls the executor thread, so every other task on that thread waits for one slow call.

## Detect
std::thread::sleep, a blocking std::fs / std::net call, or a CPU-heavy loop inside an async fn with no spawn_blocking / tokio::task::spawn_blocking.

## Bad
```
async fn fetch(url: &str) -> String {
  std::thread::sleep(Duration::from_secs(5));  // blocks the executor thread
  reqwest::blocking::get(url).unwrap().text().unwrap()
}
```

## Good
```
async fn fetch(url: &str) -> String {
  tokio::time::sleep(Duration::from_secs(5)).await;
  reqwest::get(url).await.unwrap().text().await.unwrap()
}
```

## Reviewer guidance
- Name the executor and who else shares the thread.
- For unavoidable blocking work, require spawn_blocking.
- The same applies to CPU-bound loops: move them off the executor.
