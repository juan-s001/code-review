---
id: iac.security.secrets-in-state
dimension: D5
default_severity: Blocker
applies_to: [terraform, kubernetes]
golden: []
---

## Intent
Secrets written into Terraform state, a manifest, or a ConfigMap are stored in plain text and readable by anyone with access to that store — and state is often shared more widely than the secret should be.

## Detect
A plaintext password, key or token in a .tf file, a Kubernetes Secret with plain values in git, a ConfigMap holding credentials, or a secret passed as a plain variable with no sensitive flag.

## Bad
```
variable "db_password" {
  default = "hunter2"  # in git, in state, in plain text
}
```

## Good
```
variable "db_password" {
  type = string
  sensitive = true  # value comes from the vault/CI secret store, never from the repo
}
```

## Reviewer guidance
- State files contain secrets even when the config does not — require remote state with encryption.
- Kubernetes Secrets are base64, not encryption: require sealed secrets or an external secrets operator.
- A secret found in git needs rotation, not just removal — the history still has it.
