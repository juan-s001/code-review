---
id: rb.security.string-sql
dimension: D5
default_severity: Blocker
applies_to: [rails]
golden: []
---

## Intent
SQL built by interpolating user input is injection: the input becomes code in the target language.

## Detect
String interpolation into a where / order / select fragment, or find_by_sql with an interpolated string.

## Bad
```
User.where("name = '#{params[:name]}'")  # injection
```

## Good
```
User.where("name = ?", params[:name])  # or: User.where(name: params[:name])
```

## Reviewer guidance
- Parameterize the query; never quote-escape your way out of injection.
- For dynamic column names (order/sort), require an allowlist.
- Brakeman flags this mechanically; flag the cases it misses or the ones with real consequence.
