---
id: py.security.object-level-authz
dimension: D5
default_severity: Blocker
applies_to: [django, flask, fastapi]
golden: [GC-02]
---

## Intent
An endpoint that accepts an object ID must verify that the authenticated user may act on that object. Authentication proves identity, not ownership.

## Detect
A handler takes an identifier from the URL, body or query and uses it in a lookup or mutation with no filter on the current user or tenant, and no explicit permission check.

## Bad
```
@app.route("/api/invoices/<invoice_id>", methods=["DELETE"])
@login_required
def delete_invoice(invoice_id):
    Invoice.query.filter_by(id=invoice_id).delete()
    db.session.commit()
    return {"status": "deleted"}, 200
```

## Good
```
Invoice.query.filter_by(id=invoice_id, user_id=current_user.id).first_or_404()
# delete only the row that matched; a miss returns 404, which also avoids confirming the ID exists
```

## Reviewer guidance
- Name the attack: any signed-in user can act on another user's object by changing the ID.
- Prefer scoping the query over adding a check after the fetch.
- Ask for a negative test: user A cannot reach user B's object.
- Look for sibling endpoints that use the same pattern.
