---
id: iac.security.least-privilege
dimension: D5
default_severity: Major
applies_to: [terraform, kubernetes]
golden: []
---

## Intent
An overbroad permission (admin, *, or a wildcard resource) turns any compromise of that identity into a compromise of everything it can touch.

## Detect
An IAM policy, role, ClusterRole, or service account with *, admin, or a wildcard action/resource, where a narrower set would do.

## Bad
```
resource "aws_iam_policy" "app" {
  policy = jsonencode({ Statement = [{ Effect = "Allow", Action = "*", Resource = "*" }] })
}
```

## Good
```
resource "aws_iam_policy" "app" {
  policy = jsonencode({ Statement = [{ Effect = "Allow",
    Action = ["s3:GetObject", "s3:PutObject"], Resource = ["arn:aws:s3:::app-bucket/*"] }] })
}
```

## Reviewer guidance
- Name the permission and what it grants beyond the workload's need.
- Wildcard resources are the usual smell; wildcard actions are worse.
- Ask what the workload actually calls — that list is the policy.
