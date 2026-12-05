---
id: sh.security.eval-usage
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
eval executes its argument as shell code, so any untrusted data in that string is arbitrary command execution.

## Detect
eval, or a variable expanded into a command string that is then executed, on data from arguments, files, or the network.

## Bad
```
eval "process $user_input"  # user_input="x; rm -rf ~" runs the rm
```

## Good
```
process "$user_input"  # pass the value as an argument, never as code
```

## Reviewer guidance
- There is almost never a safe use of eval on untrusted input — name the input and the command it becomes.
- Arrays ("${args[@]}") are the usual replacement for building commands dynamically.
- Raise the finding even when the input is 'only' from a config file: config is data too.
