# Code review — Request changes

_Model: Fake (test) / fake-1 · Mode: thorough_

## Summary
Login code interpolates user input into SQL and ships a hardcoded password.

## Findings
_2 finding(s): 1 Critical, 1 High_

### [Critical] SQL injection [Security] — `vulnerable_sample.py:8` (CWE-89)

username is interpolated directly into the query string.

**Fix:** Use a parameterized query: conn.execute("SELECT * FROM users WHERE name = ?", (username,)).

### [High] Hardcoded secret [Security] — `vulnerable_sample.py:4` (CWE-798)

Production password is in source code.

**Fix:** Move it to an env var or secrets manager and rotate it.

## What's good
- Small, readable functions.

---
> **Note:** this output was produced by the test suite's *fake* provider
> against `tests/fixtures/vulnerable_sample.py` — it is NOT a live model
> call. It shows the exact format a real review returns. Run a live one
> with e.g. `python -m codereview review tests/fixtures/vulnerable_sample.py --model ergo`.
