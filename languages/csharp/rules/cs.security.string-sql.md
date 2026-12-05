---
id: cs.security.string-sql
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
SQL built by concatenating user input is injection: the input becomes code in the target language.

## Detect
String interpolation or concatenation into a SQL statement, FromSqlRaw with an interpolated string, or a dynamic ORDER BY / table name from input.

## Bad
```
var users = _db.Users.FromSqlRaw($"SELECT * FROM Users WHERE Name = '{name}'").ToList();
```

## Good
```
var users = _db.Users.FromSqlInterpolated($"SELECT * FROM Users WHERE Name = {name}").ToList();
// or: _db.Users.Where(u => u.Name == name)
```

## Reviewer guidance
- FromSqlRaw with parameters is safe; FromSqlRaw with interpolation is not — the method name is the trap.
- For dynamic identifiers, require an allowlist, not interpolation.
- Check sibling queries in the same module for the same pattern.
