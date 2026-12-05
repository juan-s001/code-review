---
id: sh.design.parse-ls-output
dimension: D1
default_severity: Minor
applies_to: []
golden: []
---

## Intent
Parsing ls output breaks on filenames with spaces, newlines or leading dashes, because ls output is formatted for humans, not for scripts.

## Detect
A for loop over $(ls ...), ls piped to while read, or ls output captured into a variable and split.

## Bad
```
for f in $(ls *.log); do gzip "$f"; done  # breaks on 'my log.log'
```

## Good
```
for f in *.log; do gzip "$f"; done  # the glob is the list; no parsing needed
```

## Reviewer guidance
- The glob is the fix in almost every case; find -print0 with a while read -d '' loop is the other one.
- Filenames with newlines are the edge case that proves the point — ls cannot represent them safely.
- ShellCheck (SC2045) flags this mechanically.
