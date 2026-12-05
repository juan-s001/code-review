---
id: kt.security.untrusted-deserialization
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Deserializing untrusted bytes with Java serialization or a polymorphic JSON configuration is remote code execution: the payload decides what runs.

## Detect
ObjectInputStream.readObject(), or a kotlinx.serialization / Jackson polymorphic setup with an open allowlist, on data from a user, a queue, a file upload or the network.

## Bad
```
val o = ObjectInputStream(req.inputStream).readObject()  // attacker-controlled bytes
```

## Good
```
@Serializable
data class User(val id: String, val name: String)
val user = Json.decodeFromString<User>(body)  // fixed target type, no polymorphism
```

## Reviewer guidance
- Java native serialization of untrusted data is never acceptable; there is no safe configuration.
- If polymorphic types are needed, require an allowlisted set of subclasses.
- Ask for a test that feeds a malicious payload and expects rejection.
