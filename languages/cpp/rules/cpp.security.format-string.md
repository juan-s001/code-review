---
id: cpp.security.format-string
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
A user-controlled format string turns printf into a read/write primitive: %x leaks stack memory, %n writes to it.

## Detect
printf / sprintf / fprintf called with a non-literal format argument, or a user string passed as the format instead of an argument.

## Bad
```
printf(user_input);  // %x leaks memory, %n writes to it
```

## Good
```
printf("%s", user_input.c_str());  // the input is data, never the format
```

## Reviewer guidance
- The fix is always the same: a literal format string, the input as an argument.
- Prefer std::format or iostreams, which have no format-string channel at all.
- sprintf into a fixed buffer is a second finding: use snprintf.
