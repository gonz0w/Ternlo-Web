# Ternlo-Web project policy

## Start here

Read [the purpose](README.md), [Agent Temper](.agent-temper/METHOD.md#start-here),
the [GitHub profile](.agent-temper/profiles/github.md), the selected
[issue and its discussion](https://github.com/gonz0w/Ternlo-Web/issues) and open reviews.
Use [the workflow](.agent-temper/docs/reference/workflow.md) for each action.
Before design, read [architecture](docs/DESIGN.md) and [security](SECURITY.md).
Before checks or delivery, read [verification](CONTRIBUTING.md) and
[Temper verification](.agent-temper/docs/reference/verification.md).
Before requesting a capability, use [the upstream process](docs/CAPABILITIES.md).

## Decisions and authority

This is a new public design project. The initial assignment covers documentation,
tracker configuration and initial publication only. No shipping implementation,
supported runtime release, deployment target, service account or production data.
Ternlo on BEAM is the development target. PostgreSQL is the first relational
integration. Tests start locally with synthetic data. Record exact toolchain,
host and support scope when introducing a runnable example. No website conversion.

The maintainer owns policy, priorities, new dependencies, security boundaries,
licensing, merge, release and external actions. Record a decision on its issue
and update affected policy through review before depending on it. Until settled,
defer only the affected work. Routine design and testing within assigned scope
belong to the named lead. No ongoing permission to spend, deploy, publish,
access secrets, change other checkouts, delete work or bypass checks. The initial
public setup is a one-time exception to the future PR route. The [BSD 3-Clause License](LICENSE)
covers original material. Preserve the bundled third-party license.

## Work and delivery

GitHub Issues alone own scope, progress, dependencies and continuation.
Use the six stock status labels in the pinned profile. Resume existing work first.
After maintainer authorization, select the lowest numbered unblocked ready issue
in the earliest open milestone unless priority is explicitly changed. Backlog
requires triage. A closed dependency calls for reassessment. Limit work to one
active delivery per repository. Claim it on the issue and record outcome,
exclusions, lead, dependencies and acceptance before edits. Stop after two
unexplained failures of the same approach, record evidence and replan.
Route discoveries to separate issues and keep private reports out of public threads.

One coherent batch per PR to main. Require independent review, exact candidate
checks, green applicable hosting gates and maintainer merge. Record revision,
checks, limits, next owner and remaining gates. No automatic release. No
pre-existing product CI or signing rule is assumed. Respect current server rules.

## Method and storage

Select core and GitHub only at the [recorded pin](.agent-temper/SOURCE.md).
No custom label mapping, routing, strict-test-first profile or extra extension.
Retain the unchanged offline bundle. Review pin changes with license, diff,
hashes, policy impact and rollback to the prior commit.

Before substantial output apply [artifact rules](.agent-temper/docs/reference/artifact-lifecycle.md).
The current docs check creates no persistent output. Keep compact public evidence
on the issue. For future runners propose space and cleanup checks before enabling
them. Default ceiling for disposable work is 256 MiB total under ignored
.work/ per checkout, at most two recent cycles. Check free space first and stop
before exceeding either limit. No persistent database, downloads or release
archives under that allowance. Record separate storage decisions before those
runs. The lead reviews candidates after checks. Only remove explicitly authorized
rebuildable outputs after preserving required evidence. The maintainer releases
failure, incident and recovery holds.
