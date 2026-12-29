# Typed routes

[Web routes](../src/routes.ternlo) is a pure Ternlo module. See the
[caller test](../src/routes_test.ternlo) for a complete example and
[verification commands](../CONTRIBUTING.md#routing-checks) to run it.

## Registration

Build a small, trusted list of `Route` records at startup. Supply a unique
nonempty name, `Get` or `Post`, an ordered list of parts, and either
`Some(Public)` or `Some(Protected)`. Call `routes.compile` once. On `None`,
stop before opening a listener. Only the resulting opaque router can be
passed to `resolve`, `url` and `inventory`. The inventory returns all
declarations in order, including protected endpoints and their policies.

| Part | Matches | Captured value |
| --- | --- | --- |
| `Fixed(s)` | The exact decoded segment | None |
| `Slug("slug")` | Any accepted segment, including digits | `Word(s)` with text available through `routes.string(s)` |
| `Integer("id")` | Positive decimal digits without leading zeros | `Id(n)` |

Build checked literals or word arguments with `routes.segment` on one
segment's bytes. Empty parts describe the root path. Parameter names must
be nonempty and unique within a route. Compilation rejects any two routes
that can match the same method and path, even when their policies differ.
For example, a slug overlaps an integer, and a fixed `7` overlaps both.
A fixed `new` and an integer can coexist. Different methods may share a path.

## Resolution and links

Pass an exact method string and raw path bytes without the query to
`routes.resolve`. The first version accepts up to 256 bytes including the
leading slash. Split on literal slashes and decode percent escapes once.
Each nonempty segment permits ASCII letters, digits, hyphen, underscore and
tilde. Reject all other bytes, including dots, encoded separators, leftover
percent signs and non-ASCII text. This limited slug alphabet keeps generated
paths local and unambiguous. No case folding or trailing slash normalization.

| Decision | Meaning |
| --- | --- |
| `BadRequest` | Malformed or out-of-bounds path (400) |
| `NotFound` | No typed path matches (404). An invalid ID can still match a separately declared literal. |
| `MethodNotAllowed` | A typed path matches only other methods (405) |
| `Denied` | Protected route with no identity provider. No handler or captures returned. |
| `Dispatch(name, values)` | Public route selected. The caller still owns application and write checks. |

No identity provider is wired. Protected routes always deny. There is no
caller-supplied authentication flag. A public match does not waive origin,
CSRF or object permissions in the [browser contract](BROWSER.md).

Use `routes.url(router, name, values)` to generate a canonical local path.
For example, a route named `show` with a fixed `p`, a slug and an integer
can match `/p/%41-z/12` and rebuild `/p/A-z/12`. Missing, extra or mistyped
values, nonpositive IDs, unknown names and oversized paths return `None`.
Generating a link grants no access. The result is a path string and still
needs context-specific escaping before inclusion in HTML.

## Host boundary

These decisions are tested in memory. The [starter](../examples/hello/src/app.ternlo)
remains a separate GET-only workspace. The [pinned launcher](https://github.com/gonz0w/Ternlo/blob/876c72418f3b0582e2b1c146bb2d6268c131a7cc/compiler/ops/hosts/loopback.exs#L147-L185)
passes a String path and limits response statuses. Its
[standard text operations](https://github.com/gonz0w/Ternlo/blob/876c72418f3b0582e2b1c146bb2d6268c131a7cc/compiler/lib/ternlo/stdlib.ex)
cannot split that string into segments or expose its bytes. HTTP integration
needs a checked path boundary, method handling and status propagation under
[Ternlo #2](https://github.com/gonz0w/Ternlo/issues/2). No alternate listener
or native adapter is included.
