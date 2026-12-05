---
id: iac.security.public-exposure
dimension: D5
default_severity: Blocker
applies_to: [terraform, kubernetes]
golden: []
---

## Intent
A publicly reachable storage bucket, database, load balancer or ingress turns a configuration mistake into data exposure for anyone on the internet.

## Detect
A public ACL or policy on an S3 bucket / storage account, a 0.0.0.0/0 ingress to a data store, a LoadBalancer service with no restriction, or a public ingress with no auth.

## Bad
```
resource "aws_s3_bucket_acl" "data" {
  bucket = aws_s3_bucket.data.id
  acl    = "public-read"  # anyone on the internet can read the bucket
}
```

## Good
```
resource "aws_s3_bucket_public_access_block" "data" {
  bucket = aws_s3_bucket.data.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
```

## Reviewer guidance
- Name what is exposed and to whom: the bucket, the data, the whole internet.
- Require the public-access block (or the equivalent) as a default on every bucket.
- Check the siblings: one public bucket usually means the pattern is copied elsewhere.
