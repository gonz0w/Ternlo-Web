# Can the existing host serve the browser contract?

**Recommendation for [Web #3](https://github.com/gonz0w/Ternlo-Web/issues/3).**
Keep the numeric JSON service unchanged. Evaluate a separate, explicitly
approved host entry point for browser traffic. The existing Cowboy example
demonstrates bounded listener concurrency and request dispatch, but both
paths end at a scoped JSON handler. Neither exposes the browser contract
through the reviewed interfaces.

This is a source comparison at Ternlo commit
[`24079bb`](https://github.com/gonz0w/Ternlo/tree/24079bbf56c95be938c57486985f6b6325459725).
No service ran. The examples below describe expected outcomes derived from
that revision. They do not establish runtime support.

## Compare the same requests

Use the [four browser requests](BROWSER.md#walk-the-four-requests) exactly
as written. Reset board state and submission history before each row. Add a
public string route `GET /articles/{slug}` for this comparison only. Use
`orchard-notes` as the one accepted example and reject an empty segment.

Start at [REST registration and dispatch](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/compiler/src/ternlo_web.erl#L131-L275).
All three proposed route patterns lack the configured sensor key, so
`compile_routes/2` rejects them. The table instead sends requests to the
**unchanged** sensor service. Assume valid framing and no bearer identity
for the browser rows. REST checks authorization before matching ordinary
routes. The [Cowboy listener](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/compiler/ops/hosts/ternlo_h2.erl)
checks method and body before delegating to `h2_read/3`.

| Request | Proposed Web response | HTTP/1.1 REST | Private HTTP/2 Cowboy |
| --- | --- | --- | --- |
| Anonymous GET /greeting | 200 HTML, no write | 401 | 401 |
| Valid POST /feedback | 303 to /greeting, one write | 401 | 405 |
| Malformed POST /feedback | 400 HTML, no write | 401 | 405 |
| POST /feedback after posting rights revoked | 403 HTML, no write | 401 | 405 |
| Anonymous GET /articles/orchard-notes | 200 HTML with a string slug | 401 | 401 |
| Authorized GET /sensors/7/readings/1 with a seeded row | Outside the browser routes | 200 JSON | 200 JSON |

### Reproduce the numeric control

Use the [mature routes](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/examples/mature/src/app.ternlo)
and [scope configuration](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/examples/mature/web.json).
Assume a synthetic service identity with read permission for sensor 7 in
tenant 1, a successful lookup of sequence 1 and ordinary JSON negotiation.

1. Trace the bodyless control GET through both listeners. Both reach
   `dispatch/7`. The handler receives a database grant scoped to [1, 7],
   integer parameters sensor 7 and seq 1, `JNull` and the deadline.
   `get` returns the reading through `one` and `view`. Removing the identity
   must still give 401. Removing sensor 7 from its resources must give 403.
2. With that identity, replace 7 by `orchard-notes`. The route shape matches
   but `match_path/3` rejects the nonnumeric value with 400. Keep string
   parsing in Web.
3. Give the fixture identity write access to sensor 7. Send the valid feedback
   form bytes and media type to the same numeric path over HTTP/1.1.
   POST fails method selection with 405. PUT reaches the JSON media check
   and returns 415 before handler invocation. Preserve the existing JSON PUT
   outcomes for a successful new reading (201 with the request path in
   Location), identical repeat (204) and conflicting value (409).

## Minimum browser interface to review

| Boundary | Evidence at the pin | Proposed responsibility |
| --- | --- | --- |
| Transport and target | Cowboy binds private loopback TLS with connection and stream caps. Its callback reads method, path and headers. Only bodyless HTTP/2 GET passes. | Host admits bounded requests and passes method and unambiguous target bytes to Web. Web matches literal and string segments, rejects ambiguous input and requires explicit public or protected policy. |
| Input and cookies | [HTTP/1.1 parser](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/compiler/src/ternlo_http.erl#L19-L66) bounds headers and declared body length. REST passes decoded JSON to writes. Neither handler signature supplies browser headers. | Host enforces the [fixture limits](BROWSER.md#routes-and-trust-boundaries) before application work, including cumulative body bytes. Pass selected Content-Type, Origin, Cookie and Accept values with ambiguity checks. Web decodes forms, verifies origin and CSRF, and binds cookies to a trusted session provider. |
| Response | REST encodes JSON and sets Location only for 201. Cowboy can also stream a successful JSON list as NDJSON. | Web supplies checked HTML bytes, status and typed headers. Allow a validated local Location on 303 and distinct Set-Cookie fields for issuance or expiry. Reject invalid headers and external redirects before sending. Host owns framing. |
| Authority | REST creates a database grant from service identity and numeric resource. | Give a browser handler only declared scoped operations. A public read needs no database or synthetic bearer. Web checks the session and the application checks the selected resource. |

## Deadline and cancellation

HTTP/1.1 starts its budget before reading headers. A valid client timeout can
shorten it. Body reads, grant and handler share the resulting deadline.
`invoke/6` monitors the handler and kills it during cleanup. Socket closure
and socket errors during the wait map to 408 internally. Expiry during that
wait maps to 504. A disconnected client may receive no response.

Cowboy sets listener timeouts separately. `h2_read/3` computes a deadline
when called, after Cowboy has read the headers. Its `h2` path skips the
SSL active-mode operation. This example does not demonstrate propagation
of a stream reset to a browser write worker.

For a proposed host, start one monotonic deadline at admission. Charge
header and body reads, handler work, scoped operations and response output
to that same budget. Pass the request reference, deadline and cancellation
signal through Web. Stop work on expiry or disconnect and release resources.
Test disconnect before dispatch (zero writes), expiry during a read and
disconnect after a possible commit. In the last case reconcile by submission
identity, never retry automatically, and send a safe error only if possible.

## Compatibility decision

Reuse [Ternlo #2](https://github.com/gonz0w/Ternlo/issues/2) for the single
missing host interface covering request access, typed responses and
cancellation. The upstream question remains open at this review. A separate
Cowboy callback is a candidate because it could isolate browser transport
from the sensor service. The existing callback cannot carry a form POST.
No new dependency, host binding or compiler change is approved here.

Before enabling a listener, verify the accepted extension point at a pinned
revision. Run the table and rejection cases on isolated fixtures, preserve
the existing REST and HTTP/2 controls including NDJSON list negotiation,
and check that the browser routes cannot acquire service grants. If the
host path remains unresolved, keep the browser examples as design fixtures
and defer the listener portion of [Web #4](https://github.com/gonz0w/Ternlo-Web/issues/4).
