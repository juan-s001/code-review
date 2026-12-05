---
id: java.security.untrusted-deserialization
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Deserializing untrusted bytes with Java serialization, XStream, or an ObjectMapper with default typing enabled is remote code execution: the payload decides what runs.

## Detect
ObjectInputStream.readObject(), XStream.fromXML(), or Jackson with activateDefaultTyping / PolymorphicTypeValidator absent, on data from a user, a queue, a file upload or the network.

## Bad
```
ObjectInputStream in = new ObjectInputStream(req.getInputStream());
Object o = in.readObject();  // attacker-controlled bytes
```

## Good
```
// Prefer JSON with a fixed target type:
User user = mapper.readValue(body, User.class);  // no polymorphic typing
```

## Reviewer guidance
- Java native serialization of untrusted data is never acceptable; there is no safe configuration.
- If polymorphic types are genuinely needed, require an allowlisted PolymorphicTypeValidator.
- Ask for a test that feeds a malicious payload and expects rejection.
