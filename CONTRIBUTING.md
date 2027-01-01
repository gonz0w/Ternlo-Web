# Contributing to Ternlo-Web

Start with [project policy](PROJECT.md), read the selected issue and confirm
authorization. Work from a clean branch. Keep examples fictional and label
proposed interfaces clearly.

## Loopback starter

The [handler](examples/hello/src/app.ternlo) runs with Ternlo 0.1.0-dev on
BEAM. The verified development setup uses macOS 27.3 arm64, Erlang/OTP
29.0.5, Elixir 1.20.4 and Python 3.14.7 (standard library only). You also
need Git, tar, shasum and curl. This experiment makes no production or
cross-platform support claim.

### Prepare the host offline

Use a fresh, separate [Ternlo checkout](https://github.com/gonz0w/Ternlo/tree/876c72418f3b0582e2b1c146bb2d6268c131a7cc)
(BSD 3-Clause) at the revision below. Set `TERNLO_ROOT` to its absolute path.
Before going offline, provision the following reviewed Hex.pm archives in
`~/.hex/packages/hexpm/`. The pinned [host build](https://github.com/gonz0w/Ternlo/blob/876c72418f3b0582e2b1c146bb2d6268c131a7cc/compiler/ops/hosts/h2.sh)
checks each SHA-256 before extraction. It fails on missing or changed inputs.

| Hex archive (ISC) | Host role | SHA-256 |
| --- | --- | --- |
| cowlib-2.16.0.tar | HTTP parsing | 7f478d80d66b747344f0ea7708c187645cfcc08b11aa424632f78e25bf05db51 |
| ranch-2.2.0.tar | TCP listener | fa0b99a1780c80218a4197a59ea8d3bdae32fbff7e88527d7d8a4787eff4f8e7 |
| cowboy-2.14.2.tar | HTTP server | 569081da046e7b41b5df36aa359be71a0c8874e5b9cff6f747073fc57baf1ab9 |

Ternlo maintains the listener and these inputs. Review the host revision,
licenses and checksums together on updates, change the test pin and rerun
the lifecycle checks. Retire the host build and cache prerequisites together
when the launcher no longer needs them.

From the Ternlo-Web root, build once and check the committed workspace.

```sh
export TERNLO_ROOT=/absolute/path/to/fresh/Ternlo
(
  set -e
  cd "$TERNLO_ROOT/compiler"
  test "$(git rev-parse HEAD)" = 876c72418f3b0582e2b1c146bb2d6268c131a7cc
  git diff --quiet HEAD
  MIX_ENV=dev mix compile --warnings-as-errors
  sh ops/hosts/h2.sh
)
"$TERNLO_ROOT/compiler/bin/ternlo" format --check examples/hello
"$TERNLO_ROOT/compiler/bin/ternlo" pkg verify examples/hello
python3 -B tools/check_hello.py -v
```

Stop on any failure. The [lock](examples/hello/ternlo.lock) covers one
source module with no dependencies or capabilities. For intentional changes,
run `pkg resolve examples/hello` then `pkg review examples/hello` with the
same compiler. Inspect the source, grants and lock diff before using
`pkg approve examples/hello REVIEWED_SHA256`. Include the updated lock and
[approval receipt](examples/hello/ternlo.approved) in review. Normal startup
and checks never regenerate or approve inputs.

### Start and stop

```sh
"$TERNLO_ROOT/compiler/bin/ternlo-http-dev" examples/hello 8080
```

Keep the terminal open. After it prints the loopback URL, use another terminal.

```sh
curl --noproxy '*' --http1.1 --max-time 5 -i http://127.0.0.1:8080/
```

Expect HTTP 200 and `text/plain; charset=utf-8` with exactly 22 bytes
(`Hello from Ternlo-Web!`, no newline). The host accepts one bodyless
HTTP/1.1 GET per connection, with a 256-byte target limit and a 4096-byte
response body limit. The handler rejects other paths with HTTP 400.
There is no HTML interaction, CSS or JavaScript.

Type `stop` and press Enter in the first terminal. EOF also stops the host.
The test uses ephemeral loopback ports, checks both responses, verifies
occupied-port refusal and rebinds after shutdown. No Web build output or
database needs cleanup. After review and cleanup authorization, discard only
the disposable host build under `$TERNLO_ROOT/compiler/_build/`. Keep the
shared Hex cache intact.

## Routing checks

Use the same pinned compiler and OTP versions as the starter. From the Web
root, with the compiler built and `TERNLO_ROOT` exported, run

```sh
"$TERNLO_ROOT/compiler/bin/ternlo" format --check src
"$TERNLO_ROOT/compiler/bin/ternlo" check src
"$TERNLO_ROOT/compiler/bin/ternlo" test src
```

The [routing tests](src/routes.ternlo) exercise registration, decoding,
method selection, denied access, path limits and named URL generation.
A [second module](src/routes_test.ternlo) exercises the public interface.
No listener or Hex host archives are needed for these pure tests. See the
[route contract](docs/ROUTES.md) for the current HTTP integration limits.

## Request and response checks

Run the [routing checks](#routing-checks) over all of `src`. They include
the [HTTP fixture](src/http_test.ternlo) for request limits, local redirects,
default headers, interruption outcomes and redaction. See the
[host requirements](docs/REQUESTS.md) for the scope of each check.

After the [offline host build](#prepare-the-host-offline), run the starter
and the pinned host's separate transport tests from the Web root.

```sh
python3 -B tools/check_hello.py -v && (
  set -e
  cd "$TERNLO_ROOT/compiler"
  MIX_ENV=test mix compile --warnings-as-errors
  elixir -pa _build/test/lib/ternlo/ebin -pa _build/m16/h2/ebin ops/hosts/loopback_test.exs
)
```

The starter test expects the host to close malformed and duplicate header
requests, then serve a valid GET. The six host tests check limits before
dispatch, the shared deadline, disconnect cleanup and reuse of the single
slot. Occupied-port and killed-worker diagnostics are expected. Confirm
the test result and exit code. These commands use ephemeral loopback ports
and the same disposable host build directory.

## Feedback integration

Keep the starter pin. Use a second clean, disposable
[Ternlo checkout](https://github.com/gonz0w/Ternlo/tree/6836481d6e7915e022bfc955428b0cb6679d2834)
with the same toolchain, offline Hex inputs and maintenance process
[listed above](#prepare-the-host-offline). Check free space and
[storage limits](PROJECT.md#method-and-storage) first. Run from the Web root.

```sh
export TERNLO_FEEDBACK_ROOT=/absolute/path/to/fresh/phase3c/Ternlo
(
  set -e
  cd "$TERNLO_FEEDBACK_ROOT/compiler"
  test "$(git rev-parse HEAD)" = 6836481d6e7915e022bfc955428b0cb6679d2834
  test -z "$(git status --porcelain)"
  MIX_ENV=dev mix compile --warnings-as-errors
  MIX_ENV=test mix compile --warnings-as-errors
  sh ops/hosts/h2.sh
)
"$TERNLO_FEEDBACK_ROOT/compiler/bin/ternlo" test src
mix format --check-formatted tools/feedback_test.exs
python3 -B tools/check_feedback.py
```

Stop on failure. The [runner](tools/check_feedback.py) stages the
[fixture](examples/feedback/app.ternlo), manifest, lock, approval and the
current `src/http.ternlo` and `src/routes.ternlo` under `.work/feedback`.
It checks format, package integrity and types before running eight isolated
[wire scenarios](tools/feedback_test.exs) on ephemeral IPv4 loopback ports.
Expect eight passed scenarios. Each VM exits with its synthetic board.
The runner checks process output for fixture markers. No browser assets,
database, real credentials or persistent writes are involved.

Reuse identical staged inputs only. For intentional source changes, use
a fresh Web checkout and stage the manifest at `.work/feedback/ternlo.json`
and all three modules under `.work/feedback/src/`. Follow the starter lock
review steps with this directory and the Phase 3C compiler. Expect only
`web.app`, `web.http` and `web.routes`, no dependencies or capabilities.
Copy the reviewed lock and receipt to `examples/feedback/` and rerun.
Feedback and views check free space and the 256 MiB checkout allowance before staging.
Run one writer at a time. If a check refuses to stage, review the retained
inputs before you request cleanup. Existing files stay in place.
Revert the integration commit to restore the separate checks.

## Checked template example

Use Python 3.10+ and a separate clean [Ternlo checkout](https://github.com/gonz0w/Ternlo/tree/3f90ec449f12789f7eb4c3fd3234b5ff191a2349)
(BSD 3-Clause) for the checked host and Unicode scalar traversal. Reuse the
[offline prerequisites](#prepare-the-host-offline) and archive checks above.
Keep the starter and feedback pins unchanged. Run from the Web root.

```sh
export TERNLO_VIEWS_ROOT=/absolute/path/to/fresh/Ternlo
(
  set -e
  cd "$TERNLO_VIEWS_ROOT/compiler"
  test "$(git rev-parse HEAD)" = 3f90ec449f12789f7eb4c3fd3234b5ff191a2349
  test -z "$(git status --porcelain)"
  MIX_ENV=dev mix compile --warnings-as-errors
  MIX_ENV=test mix compile --warnings-as-errors
  sh ops/hosts/h2.sh
)
python3 -B tools/test_views.py -v
mix format --check-formatted tools/catalog.exs tools/catalog_test.exs
python3 -B tools/render.py check
"$TERNLO_VIEWS_ROOT/compiler/bin/ternlo" format --check .work/views/src
python3 -B tools/render.py serve
```

The `check` command also compiles a [synthetic template](tools/test_compiled_views.py)
in a temporary directory. It compares the rendered HTML with a handwritten
expectation for braces, backslashes and quotes in text and titles. The fixture
stays outside the approved catalog package.

Open the printed IPv4 loopback URL with JavaScript disabled. Tab to the
item and press Enter. Check the item heading, the empty list at `/empty`
and the standalone list item at `/region` in the response source. Check
focus and reflow at narrow widths and with zoom and reduced motion.
There are no CSS or script assets. The pinned browser host uses its
synthetic board profile. The catalog only reads public routes and rejects
POST. Type `stop` or send EOF to stop the listener.

The [template build](docs/TEMPLATES.md) uses the Python standard library.
Both check and serve verify the package before loading. Changed inputs or
stale generated files require a fresh Web worktree for review. To prepare
a deliberate update, use the same clean compiler pin and run

```sh
T="$TERNLO_VIEWS_ROOT/compiler/bin/ternlo"
python3 -B tools/render.py stage
"$T" pkg resolve .work/views
"$T" pkg review .work/views
```

Inspect the generated sources, lock and digest. Expect no package
dependencies or grants. Only after review, approve the reviewed digest
and copy both receipts into the example.

```sh
"$T" pkg approve .work/views REVIEWED_SHA256
cp .work/views/ternlo.lock .work/views/ternlo.approved examples/views/
python3 -B tools/render.py check
```

Review changes to the pin and host inputs together. Retire this separate
pin when the examples share a verified host. To roll back, stop the listener
and revert the catalog change. No database or deployment is involved.

## Documentation and delivery checks

From the repository root with Git, Python 3.10+ and shasum available, run

```sh
python3 -B tools/check_docs.py
(cd .agent-temper && shasum -a 256 -c SHA256SUMS)
git diff --check HEAD
git status --short
```

For the initial commit use git diff --cached --check. Inspect the entire staged
file list, public links, license notices and diff for confidential material.
The checker verifies local Markdown file targets and bundle identity. Review
heading anchors, remote destinations and examples separately. Run on the exact
candidate and record the revision, outcomes and limits.

For behavior changes first specify passing and rejected cases. Supply the exact
reproduction, build, focused tests and affected integration checks in this guide
with the first executable change. Pin dependencies with source, license, review,
maintenance and removal rationale. Repeat browser flows without JS and with
any optional enhancement. Record browser versions, keyboard, focus, zoom,
reduced motion, accessibility and compressed asset measurements. Run database
checks only on isolated disposable instances with explicit cleanup authority.
Missing required evidence blocks the affected acceptance.

Link the issue and describe scope, exclusions, checks and rollback in the PR.
Use GitHub closing keywords only for fully satisfied implementation work.
After independent review and integration reconcile issue states and blockers.
See [security guidance](SECURITY.md) before posting logs or examples.
