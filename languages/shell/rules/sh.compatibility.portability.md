---
id: sh.compatibility.portability
dimension: D9
default_severity: Minor
applies_to: []
golden: []
---

## Intent
A script that assumes bash, GNU tools, or a specific platform breaks on the next machine that runs it with sh, dash, or BSD tools.

## Detect
Bashisms ([[ ]], arrays, function keyword, &> ) in a #!/bin/sh script, GNU-only flags, or hardcoded paths such as /bin/bash or /usr/local.

## Bad
```
#!/bin/sh
if [[ "$x" == "y" ]]; then  # [[ ]] is not POSIX sh; dash fails here
  echo yes
fi
```

## Good
```
#!/bin/sh
if [ "$x" = "y" ]; then
  echo yes
fi
# or: change the shebang to #!/usr/bin/env bash and mean it
```

## Reviewer guidance
- The shebang is the contract: the script must run under the shell it names.
- Test with dash / shellcheck --shell=sh when the shebang says sh.
- Prefer POSIX constructs, or declare bash explicitly and use its features deliberately.
