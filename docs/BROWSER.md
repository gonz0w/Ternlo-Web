# Browser contract for a greeting and feedback form

This proposal covers [Web #2](https://github.com/gonz0w/Ternlo-Web/issues/2).
Walk the fictional requests below on paper. The types are illustrative and
the limits apply only to these fixtures. No listener, database or JavaScript
is required.

## Routes and trust boundaries

| Method and path | Web access policy | Application operation |
| --- | --- | --- |
| `GET /greeting` | Public, empty body | Read a greeting. Show the feedback form to a verified member. |
| `POST /feedback` | Protected, verified member, same origin and valid CSRF token | Check permission on the current feedback board and append one message if allowed. |

**Host** terminates TLS, checks framing and bounds the request before handing
data to Web. Allow one active request in this fixture. Start a single 2 s
deadline at admission. Cap the request target at 256 bytes, headers at 8 KiB
and the body at 1 KiB, including streamed bytes. Reject excess input before
application work. Pass the method, target, bounded headers and body bytes,
request reference and deadline to Web.

**Web** requires an explicit policy for each route and rejects ambiguous
registrations. Match path and method (404 for unknown path, 405 for wrong
method). Resolve the session through a trusted provider. A missing provider
must never grant protected access. For POST, check the origin and session-bound
CSRF token before dispatch. Accept only `application/x-www-form-urlencoded`
(415 otherwise). Decode once as UTF-8, rejecting bad escapes, duplicate fields,
unknown fields and missing message fields with 400. Reject missing or invalid
CSRF proof with 403. Never accept a principal or permission from a form.

**Application** receives only the relevant typed input, scoped operation and
remaining deadline. It selects the board on the server, checks current posting
rights and validates a nonblank message of at most 120 Unicode code points.
The writer uses the submission identity bound to the form on the server to
recognize repeats. Reconcile an uncertain result by that identity before
reporting success. Never automatically repeat a write.

```text
Greeting = { viewer: Guest | Member, deadline: Deadline }
Feedback = { actor: Member, message: Text, submission: SubmissionId, deadline: Deadline }
Result   = Page(CheckedHtml) | Saved | Invalid(FieldErrors) | Denied
         | TimedOut | OutcomeUnknown
Response = Html(Status, CheckedHtml) | SeeOther(LocalPath)
```

Web renders pages and errors as `text/html; charset=utf-8`, escapes text by
context and applies the [response protections](../SECURITY.md). Use
`Cache-Control: private, no-store` throughout. Only confirmed success produces
`SeeOther(/greeting)`. The host sends 303 with `Location: /greeting` and an
empty body. For `Invalid`, return 422 with safe values, a focused error summary
and links to the fields. For a timeout or unknown outcome, return a safe 504
page with a request reference. Explain uncertainty without inviting resubmission.

## Walk the four requests

Use `https://example.test` as the configured origin. Reset the board to empty
before each row. For POST, set `Origin: https://example.test`, the form media
type above and `Cookie: session=member-a`. The fictional provider resolves
`member-a` to an active member and accepts `proof-a` for this session and
submission. These labels stand in for opaque values. Keep the same inputs
for the denial case and revoke only the board permission.

| Input | Decisions in order | Browser result | Board writes |
| --- | --- | --- | --- |
| GET, no cookie or body | Host admits. Web selects public access. App supplies the greeting. Web renders a full page. | 200 HTML containing “Hello, visitor” | 0 |
| POST, `csrf=proof-a&message=Good+morning` | Host admits. Web verifies the member and form. App permits the board write and confirms it saved “Good morning”. | 303 to /greeting, followed by a read-only GET | 1 |
| POST, `csrf=proof-a&message=%ZZ` | Host admits bounded bytes. Web rejects the malformed escape before calling the app. | 400 HTML with a link back to the greeting | 0 |
| POST, `csrf=proof-a&message=Good+morning`, posting revoked | Host admits. Web verifies the member and form. App denies access to the board before invoking the writer. | 403 HTML without echoed input | 0 |

For the successful case, first load the greeting with the member cookie.
Web renders this native form using the fixture proof. Enter “Good morning”
and submit. The browser follows the redirect, so refreshing reads the greeting.

```html
<form method="post" action="/feedback">
  <input type="hidden" name="csrf" value="proof-a">
  <label for="message">Feedback</label>
  <input id="message" name="message" required>
  <button type="submit">Send feedback</button>
</form>
```

## Reproduce the REST comparison

Open [ternlo_web.erl at 24079bb](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/compiler/src/ternlo_web.erl).
Follow the HTTP/1.1 path in source. These observations describe this adapter
only. Treat each later check as an independent comparison because registration
already stops both routes.

1. In `compile_routes/2` (131–142), use scope `<<"id">>` and a four-argument
   handler. Try `{<<"GET">>, <<"/greeting">>, <<"read">>, Handler}` and
   `{<<"POST">>, <<"/feedback">>, <<"write">>, Handler}` separately.
   Both produce empty parameter keys and fail the scope membership assertion.
   As a control, `/feedback/{id}` includes the key and `match_path/3`
   (155–159) parses the segment `7` as an integer.
2. In `dispatch/7` and `authorize/2` (207–249), the anonymous GET and all
   three cookie-only POSTs lack bearer authorization. Each would yield 401
   before application route matching. The special readiness GET is separate.
3. For the scoped control POST to `/feedback/7`, assume an authorized service
   identity with write access to resource 7. All three form bodies encounter
   415 at the JSON media check (234–240), before decoding. The malformed
   escape never reaches a form parser. A resource denial at line 233 gives
   403 independently of the proposed board decision.
4. Inspect `Handler(Repo,Params,Body,{deadline,D})` (241–262). The adapter
   supplies a tenant/resource database grant, numeric parameters and JSON
   or `'JNull'`. The deadline is reusable in principle. The handler receives
   neither the browser headers nor the verified member in this signature.
5. Compare `invoke/6` (261–267) with `serve/2` (188–198). Denial maps to
   403 and both timeout cases map to 504. Success values are JSON encoded.
   The host emits JSON for non-204 responses and adds Location only for 201.
   Returning status 303 alone cannot produce the required redirect or HTML.

Keep the scoped JSON service intact. [Web #3](https://github.com/gonz0w/Ternlo-Web/issues/3)
can use these same inputs to evaluate transport alternatives.
