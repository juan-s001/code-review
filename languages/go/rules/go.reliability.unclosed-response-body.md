---
id: go.reliability.unclosed-response-body
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
An HTTP response body that is never closed leaks the connection: the transport cannot reuse it, and the client eventually cannot make new requests.

## Detect
An http.Get / client.Do call whose resp.Body is never closed, or closed only on the happy path.

## Bad
```
resp, err := http.Get(url)
if err != nil { return err }
body, _ := io.ReadAll(resp.Body)  // connection never returned to the pool
```

## Good
```
resp, err := http.Get(url)
if err != nil { return err }
defer resp.Body.Close()
body, err := io.ReadAll(resp.Body)
```

## Reviewer guidance
- Close the body even when you do not need it — and drain it first if you want reuse.
- Check the error path too: a non-2xx status still needs a Close.
- The same applies to any io.ReadCloser: files, rows, and streams.
