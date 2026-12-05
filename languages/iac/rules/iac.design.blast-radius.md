---
id: iac.design.blast-radius
dimension: D2
default_severity: Major
applies_to: [terraform, kubernetes]
golden: []
---

## Intent
A single change that touches many unrelated resources — or many environments — turns one mistake into a wide outage, with no safe way to roll back part of it.

## Detect
One Terraform apply / one manifest change spanning unrelated services or environments, a module change with no staging, or a plan that destroys and recreates a stateful resource.

## Bad
```
# one PR: new VPC + database resize + three service deploys + prod and staging
```

## Good
```
# split the change: network first (applied, verified), then data, then services — one concern per apply
```

## Reviewer guidance
- Name the blast radius: which resources, which environments, what breaks if it is wrong.
- Require a terraform plan review for every apply, and a staged rollout for shared modules.
- A plan that destroys a stateful resource (database, bucket) is a separate, Blocker finding.
