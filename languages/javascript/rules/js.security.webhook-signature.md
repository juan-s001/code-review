---
id: js.security.webhook-signature
dimension: D5
default_severity: Blocker
applies_to: [express]
golden: [GC-06]
---

## Intent
A webhook handler that never verifies the provider's signature accepts forged events from anyone who finds the URL.

## Detect
An HTTP handler for a payment or third-party webhook that parses the body and acts on it with no signature verification call (e.g. stripe.webhooks.constructEvent).

## Bad
```
app.post('/webhooks/stripe', express.json(), (req, res) => {
  const evt = parseStripeEvent(JSON.stringify(req.body));
  billing.apply(evt);  // anyone can forge this
  res.sendStatus(200);
});
```

## Good
```
app.post('/webhooks/stripe', express.raw({ type: 'application/json' }), (req, res) => {
  const evt = stripe.webhooks.constructEvent(req.body, req.headers['stripe-signature'], secret);
  billing.apply(evt);
});
```

## Reviewer guidance
- Signature checks need the exact raw body, so the route must use a raw-body parser, not express.json().
- Require the provider's verification library, never a hand-rolled check.
- This is an escalation area (payments): the report needs a human-review note.
