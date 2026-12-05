---
id: py.security.unsafe-deserialization
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Deserializing untrusted bytes with pickle, or yaml.load without a safe loader, is arbitrary code execution: the payload, not the code, decides what runs.

## Detect
pickle.loads / pickle.load, yaml.load without Loader=SafeLoader, marshal.loads, or dill/shelve on data that comes from a user, a queue, a file upload or the network.

## Bad
```
data = pickle.loads(request.body)  # attacker-controlled bytes execute code on import
```

## Good
```
data = yaml.safe_load(request.body)  # or: json.loads(...) for data that is only data
```

## Reviewer guidance
- Treat any deserializer that can construct arbitrary objects as code execution.
- If the format must stay pickle, require a signed, authenticated channel and say so in the finding.
- Ask for a test that feeds a malicious payload and expects rejection.
