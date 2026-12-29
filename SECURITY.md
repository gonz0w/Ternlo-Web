# Security policy

This is a design-stage project. No supported release, hosted service or public
test endpoint exists. Do not send sensitive reports, credentials, live data or
private logs to public issues. Use GitHub's private vulnerability reporting
option if enabled. Otherwise request a private channel from the maintainer
without disclosing details. Do not test third-party or live systems.

## Trust boundaries for the first prototype

| Boundary | Required behavior | Acceptance observation |
| --- | --- | --- |
| Browser to handler | Bound headers, body, concurrency and deadlines. Validate methods and content types. Reject ambiguous inputs. | No handler writes after rejected input. Unknown commit outcomes are reconciled by submission identity. |
| Handler to data | Explicit public or protected access. Bind parameters and constrain grants. Derive identity on the server. | A suspended member or unrelated owner cannot cause an unauthorized change. Scope checks apply to every representation. |
| Data to HTML | Contextual escaping, validated URL schemes, no dynamic executable contexts. Plain text for community content. | Text stays inert in full pages and regions. User content never controls enhancement attributes or targets. |
| Browser state | TLS for deployed sessions, opaque rotated identifiers, Secure, HttpOnly, host-only cookies and explicit SameSite. Expire and revoke server-side. | Logout and suspension remove write access. No tokens in URLs, logs or browser history snapshots. |
| Browser writes | CSRF validation and origin policy for cookie-backed writes, including logout. No state change on GET. | Missing or invalid token produces no mutation even on enhanced requests. |
| Response to cache | Private no-store for personal responses. Vary public full and partial responses on the actual negotiation header. | Two users and a guest never receive each other's private output. |
| Operations | Redact identifiers and secrets, bound logs, separate roles, document retention and recovery. | Faults expose a request reference and safe error. Review retained diagnostics independently. |

Start with a restrictive CSP, including default-src 'none', base-uri 'none',
frame-ancestors 'none', form-action 'self' and explicitly required local assets.
Keep script execution off by default. Review any same-origin script and connection
exceptions. Disable cross-origin access by default and reject untrusted redirects.
Use reviewed provider and crypto implementations. A dependency pin identifies
bytes, while review determines suitability. Test equal enforcement with JS off
and on before claiming parity.

Guidance for implementation review includes OWASP on
[authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html),
[CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html),
[output encoding](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
and [session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
