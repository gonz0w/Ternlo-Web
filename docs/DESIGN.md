# Ternlo Web design

## The first five minutes

A developer should be able to create a tiny workspace, render a greeting and
handle a form on loopback. That example needs a manifest, an entry module and a
template. PostgreSQL, accounts, JavaScript, CSS and a frontend build chain are
optional. Template creation, dev server, route inventory and database commands
are proposals until a verified toolchain and runnable examples exist.

A minimal application may stay in one file. Larger ones can group handlers,
validation, views and tests by feature. For example, articles/show reads a slug,
uses a narrow article reader and renders a view. Comments/submit receives a
verified principal and a scoped writer. Share a service only when multiple
handlers need the same rule. MVC remains possible. Requiring controllers,
repositories and models for every page adds ceremony to the small case.

## Responsibility and package boundaries

| Owner | Scope |
| --- | --- |
| Ternlo runtime | Trusted transport, TLS, scoped effects, time, entropy, database primitives and typed failures. Request missing pieces through review. |
| Web core | Route policies, request limits, safe response headers, HTML rendering, forms, CSRF integration, error mapping and test helpers. |
| [Ternlo Packages](https://github.com/gonz0w/Ternlo-Packages) | Independent validation, PostgreSQL, sessions, identity, permissions, quotas, audit, jobs and mail. |
| Optional Web adapters | Cookie and callback handling, route checks, HTTP quota responses, database integration examples, CSS and HTML enhancements. |
| Consumer | Domain permissions, retention, editorial rules, moderation and visual identity. |

Use the normal public package path. Review lock identities and scoped handles.
A trusted host adapter needs explicit approval and compatibility tests. Evaluate
the existing Cowboy demonstration before adding transport code. Preserve the
numeric JSON service application. Do not add general native loading, implicit
globals or a hidden compiler dependency for this framework.

## One request end to end

1. Match a declared method, path and access policy. Reject ambiguous routes or
   missing policies before startup. Give handlers typed path values, a deadline,
   scoped dependencies and the appropriate identity. Inventory routes for review.
2. Bound and validate input. Verify browser writes before invoking domain changes.
   Check resource access again with the selected object. Refuse protected access
   when a required provider is absent.
3. Execute one operation. Distinguish validation errors, denials, missing resources,
   timeouts and unknown write outcomes. Never automatically retry an uncertain write.
4. Render [checked HTML](TEMPLATES.md). Resolve fields and named links during build where feasible.
   Keep text, URL and trusted markup types distinct. Separate trusted literal
   templates from untrusted values. Reuse one partial for page and region output.
5. Ordinary successful form submissions redirect with 303. Invalid fields retain
   safe input, focus and a linked error summary. A negotiated region may return
   its replacement directly. Document status handling for validation responses.

## Data

Prefer reviewed, named SQL files with typed parameters, result records and
nullability. Keep scopes enforced, transactions explicit and queries bounded.
Use stable cursor ordering with a unique tie breaker. Verify schema and roles at
startup, run migrations separately and document rollback. Automatic schema
mutation, relationship loading and a mandatory ORM are excluded. Prove the
PostgreSQL integration before considering a second store.

## HTML and CSS before script

A pagination link should first work like this.

```html
<a href="/items?after=42">Next page</a>
```

An optional adapter can enhance it with hx-get and hx-target. Keep the href.
Apply the same principle to method and action on forms. Bind the target to a
trusted region. Test focus, announcements, stale responses, interrupted submits,
expired login, redirects and back navigation. No client-side role decisions.

Evaluate [HTMX](https://htmx.org/docs/#security) as the first optional adapter.
Pin and self-host reviewed bytes. Disable eval, script processing and history
storage, keep requests same-origin, exclude user content from processing and
honor CSP. A custom data-update attribute consuming the existing href or action
is a design candidate only. Compare against native navigation and HTMX on the
same fixtures. A second client needs evidence of a material benefit and an
independent security review. Target under 5 KiB compressed if pursued.

Use semantic controls, details/summary, native forms, Grid, container queries,
custom properties and reduced motion. Check focus, forced colors, print and narrow
layouts. Add popovers or dialogs only with accessible dismissal and fallbacks.
Optional styles use reset, theme, base, layout, components and overrides layers.
Measure the starter against 3–6 KiB gzip. Core requires zero style or script bytes.

## Identity and portability

Start with revocable server sessions and one reviewed OIDC integration.
Use issuer and subject for identity. Application permissions remain explicit.
Later evaluate independent credentials and recovery, passkeys and elevated
verification separately. Keep jobs and mail optional. A second unrelated
inventory example should exercise an independent package install and upgrade.
A static rendering profile is a later possibility if it proves useful to consumers.
