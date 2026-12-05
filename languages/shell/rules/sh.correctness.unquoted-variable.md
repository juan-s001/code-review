---
id: sh.correctness.unquoted-variable
dimension: D1
default_severity: Major
applies_to: []
golden: []
---

## Intent
An unquoted variable splits on whitespace and expands globs, so a filename with a space becomes two arguments — or a * becomes every file in the directory.

## Detect
A $var, ${var}, or $(...) used unquoted as a command argument, especially in rm, cp, mv, or a loop.

## Bad
```
rm $file  # file="my report.txt" deletes "my" and "report.txt"
```

## Good
```
rm "$file"  # one argument, whatever the name contains
```

## Reviewer guidance
- Quote every expansion unless word-splitting is the intent — and then say so in a comment.
- The same applies to $@ (use "$@") and to command substitution.
- ShellCheck (SC2086) enforces this mechanically; flag the cases with real consequence.
