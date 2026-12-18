---
name: security
description: Hardens code at trust boundaries covering validation, authorization, injection, secrets, dependencies and logging. Use when code handles untrusted input, identity, secrets or personal data.
---

# Security

Find every trust boundary a change touches and make each one fail closed.

## When to use

- Code accepts input from a user, another service, a file, a queue, a webhook, or a model.
- Authentication, sessions, tokens, permissions, secrets, or personal data are involved.
- A dependency is added or upgraded, or infrastructure permissions change.
- This skill is never a candidate for shortcuts. A smaller diff is not a reason to skip a
  control; say so if asked to.

## Procedure

1. Threat-model in five questions before reading for bugs:
   1. What is valuable here (data, money, access, availability)?
   2. Who can reach this code, and with what identity?
   3. What can they send that the author did not expect?
   4. Which control stops each of those, and where does it live?
   5. How would we know it happened (log, alert, audit trail)?
2. Validate at the boundary, once, with an allowlist: type, length, range, format, and enum
   membership. Reject, do not repair. Canonicalise (decode, normalise paths and Unicode)
   before validating, and validate on the server even when the client already does.
3. Separate authentication from authorization. Authn proves who; authz decides whether this
   caller may do this action to this specific object. Check ownership or tenancy on every
   object fetched by id, in the data access layer, not only at the route. Default deny.
4. Close each injection class with its structural fix, not with escaping by hand:
   - SQL: parameterised queries; allowlist any identifier that must be dynamic.
   - OS command: argument arrays with no shell; never concatenate into a command string.
   - HTML and script: context-aware output encoding, plus a content security policy.
   - Path: resolve, then verify the result is inside the allowed root.
   - Server-side request forgery: allowlist destinations; block internal ranges after DNS
     resolution and on redirects.
   - Deserialisation and templates: never feed untrusted data to formats that execute.
   - Model prompts: treat retrieved or user text as data; gate tool calls on authz, not on
     what the text asks for.
5. Handle secrets as radioactive: read from the environment or a secret manager at runtime,
   never commit, log, echo, or embed in a URL. Rotate anything that was exposed, even briefly.
   Hash passwords with a slow, salted algorithm; compare tokens in constant time.
6. Check the supply chain: pin versions with a lockfile, run the ecosystem's audit command,
   verify a new package's name, maintainers, and install scripts before adding it.
7. Apply least privilege to every credential, role, token scope, and network rule touched.
   Wildcards in resource or action need a written reason.
8. Log safely: record who, what, when, and outcome for security events; never log secrets,
   tokens, full payloads, or personal data. Neutralise newlines in logged user input.
9. Walk the OWASP Top 10 as a checklist and answer each for this change: broken access
   control, cryptographic failures, injection, insecure design, security misconfiguration,
   vulnerable and outdated components, identification and authentication failures, software
   and data integrity failures, logging and monitoring failures, server-side request forgery.
10. Report findings ranked by exploitability and impact. Fix the high ones in this change.

## Checks

- Each entry point has validation that rejects a malformed and an oversized input, by test.
- A test proves user A cannot read or modify user B's object by changing an id.
- No query, command, path, or URL is built by concatenating untrusted input.
- A search of the diff finds no secret, token, or key, and no secret in logs or error text.
- The dependency audit is clean or each remaining finding has a stated reason.
- Errors returned to clients carry no stack trace, query text, or internal hostname.

## Output

```
Boundaries touched: <entry point -> data or action reached>
Findings:
- [<high | medium | low>] <file:line> <weakness> - exploit: <how> - fix: <what>
Top 10 walk: <category: ok | finding ref | not applicable>, ...
Fixed in this change: <list>
Deferred, with owner and reason: <list or none>
Residual risk: <what remains and why it is acceptable, or none>
```

## Pitfalls

- Checking that the caller is logged in and calling that authorization.
- Denylists. Attackers have more encodings than the list has entries.
- Trusting internal callers, signed-looking headers, or hidden form fields.
- Writing a custom cipher, token format, or password hash. Use the vetted library.
- Catching an exception around a security check and continuing. Fail closed.
- Reproducing a real secret or real personal data in the report itself.
