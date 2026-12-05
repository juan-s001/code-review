---
id: py.security.string-sql-shell
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
SQL or shell text built by concatenating user input is injection: the input becomes code in the target language.

## Detect
String formatting, f-strings or + concatenation that places a variable into a SQL statement, a shell command, or a subprocess call with shell=True.

## Bad
```
cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")
os.system("convert " + user_path + " out.png")
```

## Good
```
cursor.execute("SELECT * FROM users WHERE name = %s", (name,))
subprocess.run(["convert", user_path, "out.png"], check=True)  # no shell, argv list
```

## Reviewer guidance
- Parameterize the query; never quote-escape your way out of injection.
- For dynamic identifiers (table/column names), require an allowlist, not interpolation.
- Check sibling queries in the same module for the same pattern.
