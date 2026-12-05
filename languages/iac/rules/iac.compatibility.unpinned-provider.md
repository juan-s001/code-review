---
id: iac.compatibility.unpinned-provider
dimension: D9
default_severity: Major
applies_to: [terraform, kubernetes]
golden: []
---

## Intent
An unpinned provider or module version means the next init downloads whatever is newest, so the same configuration can produce different infrastructure on different days.

## Detect
A required_providers block without a version constraint, a module source without ?ref=, or a container image tagged latest.

## Bad
```
terraform {
  required_providers {
    aws = { source = "hashicorp/aws" }  # no version: any release is accepted
  }
}
```

## Good
```
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
# pin module sources with ?ref=v1.2.3 and images with a digest
```

## Reviewer guidance
- Pin providers, modules and images; a digest is stronger than a tag.
- Version bumps belong in their own change, with a plan review — never as a side effect of an init.
- Lock files (terraform.lock.hcl) must be committed and reviewed.
