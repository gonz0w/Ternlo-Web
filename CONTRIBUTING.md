# Contributing to Ternlo-Web

Start with [project policy](PROJECT.md). No runtime commands ship yet.
For the first design task, open [issue 2](https://github.com/gonz0w/Ternlo-Web/issues/2),
read its acceptance cases and confirm authorization. Work from a clean branch.
Keep examples fictional and label proposed interfaces clearly.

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
