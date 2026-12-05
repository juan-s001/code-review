---
id: rb.security.mass-assignment
dimension: D5
default_severity: Blocker
applies_to: [rails]
golden: []
---

## Intent
Permitting a sensitive attribute in strong parameters lets any user set it — including role, admin flags, or another user's id — by adding one field to the request.

## Detect
A params.permit / permit! call that includes role, admin, user_id, price, or another privileged attribute, or a model update from unfiltered params.

## Bad
```
def user_params
  params.require(:user).permit(:name, :email, :admin)  # any user can set admin: true
end
```

## Good
```
def user_params
  params.require(:user).permit(:name, :email)  # admin is set only by an admin-only action
end
```

## Reviewer guidance
- Name the attribute and what it grants: admin, role, price, owner id.
- permit! (allow everything) is a Blocker on its own.
- Ask for a test: a non-admin request setting admin: true is ignored.
