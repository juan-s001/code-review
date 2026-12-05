# Changelog

All notable changes to this pack are documented here.
Versioning: patch = wording only; minor = new rules; major = severity or verdict change (requires a full golden-suite pass).

## 1.0.0 — 2026-12-03

Initial release. Rules added:
- `go.reliability.swallowed-error` — D7, Major (golden GC-04)
- `go.correctness.ignored-error` — D1, Major
- `go.concurrency.goroutine-leak` — D10, Major
- `go.perf.defer-in-loop` — D6, Minor
- `go.concurrency.data-race` — D10, Major
- `go.correctness.nil-interface` — D1, Major
- `go.reliability.unclosed-response-body` — D7, Major
- `go.design.error-wrapping` — D2, Minor
