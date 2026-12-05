---
id: iac.reliability.missing-resource-limits
dimension: D7
default_severity: Major
applies_to: [kubernetes]
golden: []
---

## Intent
A container with no resource requests and limits can consume the whole node, starving every other workload on it — and the failure looks like everyone else's problem.

## Detect
A Deployment / StatefulSet / Job container spec with no resources.requests and resources.limits (CPU and memory).

## Bad
```
containers:
- name: api
  image: api:1.2.3
  # no resources: one bad request can take the node
```

## Good
```
containers:
- name: api
  image: api:1.2.3
  resources:
    requests: { cpu: "250m", memory: "256Mi" }
    limits: { cpu: "500m", memory: "512Mi" }
```

## Reviewer guidance
- Requests drive scheduling; limits drive protection — both are needed.
- Ask how the numbers were chosen: measured usage, not a guess.
- kube-linter and checkov enforce this mechanically.
