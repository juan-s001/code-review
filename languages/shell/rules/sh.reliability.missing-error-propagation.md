---
id: sh.reliability.missing-error-propagation
dimension: D7
default_severity: Major
applies_to: []
golden: []
---

## Intent
A script that ignores failing commands keeps running after the step it depended on failed, and the failure surfaces much later — or never.

## Detect
A script without set -euo pipefail (or equivalent checks), a command whose exit status is never tested, or a pipeline whose earlier stages can fail silently.

## Bad
```
cp "$src" "$dst"
process "$dst"  # runs even when the copy failed
```

## Good
```
set -euo pipefail
cp "$src" "$dst" || { echo "copy failed" >&2; exit 1; }
process "$dst"
```

## Reviewer guidance
- Name the command whose failure is ignored and what runs anyway.
- set -euo pipefail is the baseline; commands that may legitimately fail need an explicit || true with a comment.
- Pipelines need pipefail: without it, only the last stage's status is checked.
