---
id: rb.security.unsafe-eval
dimension: D5
default_severity: Major
applies_to: []
golden: []
---

## Intent
eval on a string that comes from outside the code is arbitrary code execution: the input, not the author, decides what runs.

## Detect
eval / instance_eval / class_eval / send with a computed method name on data from a user, a file, a queue or the network.

## Bad
```
eval(params[:formula])  # the user can run any Ruby code in the process
```

## Good
```
# Prefer a parser for the DSL (e.g. Dentaku for formulas), or an allowlist of operations:
result = FORMULA_PARSER.parse(params[:formula]).evaluate(vars)
```

## Reviewer guidance
- Treat eval on untrusted input as code execution, not a convenience.
- Raise to Blocker when the evaluated string reaches user input directly.
- instance_eval on a trusted template is different — say which one it is.
