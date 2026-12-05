---
id: js.security.innerhtml-xss
dimension: D5
default_severity: Blocker
applies_to: []
golden: []
---

## Intent
Assigning untrusted data to innerHTML (or dangerouslySetInnerHTML, document.write, or insertAdjacentHTML) executes attacker HTML and script in the victim's session.

## Detect
innerHTML / outerHTML / document.write / dangerouslySetInnerHTML receiving data that comes from a user, an API, a URL parameter or a database, without sanitization.

## Bad
```
el.innerHTML = `<p>${comment.text}</p>`;  // comment.text can carry <img onerror=...>
```

## Good
```
el.textContent = comment.text;  // or: el.innerHTML = DOMPurify.sanitize(markdownToHtml(comment.text));
```

## Reviewer guidance
- textContent is the fix when the value is text, not markup.
- If markup is genuinely needed, require a sanitizer (e.g. DOMPurify) with an explicit allowlist.
- Check the same component for other sinks: href="javascript:", eval, and template injection.
