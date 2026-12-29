# Request limits and response defaults

[web.http](../src/http.ternlo) checks a bounded request snapshot and produces
a response and a redacted log line. It is a pure Ternlo module. The
[local fixture](../src/http_test.ternlo) supplies synthetic host metadata
and a callback. The [starter](../examples/hello/src/app.ternlo) still uses
the pinned launcher's fixed GET contract.

## Before handler work

The trusted host owns the socket, wire framing and concurrency slot. It must
measure bytes before normalization, reject malformed and duplicate headers,
limit reads as they arrive and start one monotonic deadline at admission.
Only the host supplies the counts, framing decision and time remaining.
Client headers cannot set these values. Web checks the snapshot again before
calling the supplied handler. A count in a snapshot alone cannot limit
allocation or cancel running work.

| Input to `serve` | Check | Refusal |
| --- | --- | --- |
| Active requests including this one | Exactly one | 503 |
| Remaining milliseconds | 1 through 2000 | 504 on expiry, 400 above budget |
| Framing and measurements | Valid framing and positive target and header byte counts | 400 |
| Raw request target including query | At most 256 bytes | 414 |
| Header block including terminator | At most 8192 bytes | 431 |
| Body | At most 1024 bytes, both declared and cumulative | 413 |
| Declared length if present | Nonnegative and equal to bytes received | 400 |

Represent an empty body with an empty list. Every chunk must contain at
least one byte. The counter stops at the first excess byte. The host must
retain the original deadline across body checks, handler work and output.
The callback receives the remaining time measured at handoff. The caller
still owns [routing](ROUTES.md), identity and write authorization.

## Responses and logging

The host must assign a distinct positive signed 64-bit serial to each
request. `request_id` validates its range. Use the resulting `req-<serial>`
only for correlation, never as a credential or submission identity.
`serve` invokes the callback at most once. Only the following outcomes exist.

| Outcome | Response |
| --- | --- |
| `NoContent` | Empty 204 |
| `Saved(location)` | Empty 303 with a checked local Location after confirmed success |
| `Failed` | Generic plain-text 500 with the reference |
| `Expired` or `OutcomeUnknown` | Plain-text 504 with the reference and uncertainty notice, if delivery is possible |
| `Disconnected` | No response |

Build a destination with `http.destination(router, name, values)`. It
requires a registered GET route and uses the named URL builder. No raw
Location value can enter the response. A redirect conveys no access rights.
The opaque response exposes status, body and serialized fields. Every
response includes the [restrictive CSP](../SECURITY.md), private no-store
caching, nosniff and a request reference. The log line contains only the
reference and status or disconnect marker. Emit that line without dumping
the request, application error or response. Plain text is the current error
format pending checked HTML rendering.

## What remains with the host

The [pinned adapter](https://github.com/gonz0w/Ternlo/blob/876c72418f3b0582e2b1c146bb2d6268c131a7cc/compiler/ops/hosts/loopback.exs#L149-L185)
accepts bodyless GET, supplies selected headers and fixes response fields.
It cannot deliver the full request snapshot or send these Web responses.
Its worker tests cover expiry and disconnect before the pure call.
[Local checks](../CONTRIBUTING.md#request-and-response-checks) exercise both
layers separately.

Before connecting the two layers, verify streamed body limits, host-issued
references, wire headers and statuses, and cancellation during a scoped
operation under [Ternlo #2](https://github.com/gonz0w/Ternlo/issues/2).
The host must release the slot and cancel outstanding work on timeout
or disconnect. Reconcile possible commits by server-side submission
identity under the [browser contract](BROWSER.md). Never retry a write
automatically. No live write or production cancellation is exercised here.
