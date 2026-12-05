---
id: sh.security.temp-file
dimension: D5
default_severity: Major
applies_to: []
golden: []
---

## Intent
A predictable temp file name lets another user pre-create it (or symlink it at a target), so the script writes to — or overwrites — a file it did not intend to.

## Detect
A hardcoded /tmp/name, $$ in a temp name, or a redirect to a predictable temp path, instead of mktemp.

## Bad
```
tmp=/tmp/report-$$.txt
echo "$data" > "$tmp"  # predictable: another user can pre-create or symlink it
```

## Good
```
tmp=$(mktemp /tmp/report.XXXXXX)
trap 'rm -f "$tmp"' EXIT
echo "$data" > "$tmp"
```

## Reviewer guidance
- Name the attack: symlink following or pre-creation by another local user.
- mktemp plus a trap for cleanup is the fix; $$ alone is not unpredictable enough.
- The same applies to temp directories: mktemp -d.
