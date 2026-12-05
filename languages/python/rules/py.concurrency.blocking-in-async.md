---
id: py.concurrency.blocking-in-async
dimension: D10
default_severity: Major
applies_to: []
golden: []
---

## Intent
A blocking call inside async code stalls the whole event loop: every other request on that loop waits for one slow call.

## Detect
time.sleep, requests.get, open() on a slow path, or a CPU-heavy loop inside an async def, with no await to an async equivalent and no run_in_executor / to_thread.

## Bad
```
async def fetch(url):
    time.sleep(5)  # blocks the event loop for every concurrent request
    return requests.get(url).text
```

## Good
```
async def fetch(url):
    await asyncio.sleep(5)
    async with aiohttp.ClientSession() as s:
        async with s.get(url) as r:
            return await r.text()
```

## Reviewer guidance
- Name the blast radius: one slow call delays all coroutines on the loop.
- For unavoidable blocking work, require asyncio.to_thread or run_in_executor.
- The same rule applies to CPU-bound loops: move them off the loop.
