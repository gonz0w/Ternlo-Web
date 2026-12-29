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
the request, application error or response. Errors remain plain text in both the feedback
and [checked catalog](TEMPLATES.md) examples.

## Loopback integration

The GET starter retains its original host. The separate
[feedback check](../CONTRIBUTING.md#feedback-integration) uses the
[Phase 3C host](https://github.com/gonz0w/Ternlo/tree/6836481d6e7915e022bfc955428b0cb6679d2834/compiler/ops/hosts)
with the checked `browser-feedback-web-v1` profile. Ternlo reads and bounds
the wire input. It passes one complete body and measured metadata to
[web.app](../examples/feedback/app.ternlo). Web reuses `http.admission` from
`serve` before resolving a route. The host profile has its own typed reply
and operation decision, so the pure `serve` callback and log line remain
separate unit checks.

A public GET returns plain text. The protected POST accepts only the fixed
synthetic feedback form. Web checks the named GET destination before
requesting a save. Ternlo checks the original request again and emits a 303
to `/greeting` only on a confirmed receipt. The operation key belongs to the
synthetic board. A request reference cannot recover a receipt.

Transport rejections precede Web dispatch. Application refusals run Web
once and never enter the write operation. Errors have generic bodies and a
host request ID in the headers. Expiry or disconnect during held work ends
silently. The test reads the scoped record after cleanup, checks attempt
counts and exercises slot reuse. Never retry a write automatically. These
observations cover one disposable board and process output. Durable recovery,
production logging and real identity remain unverified.
