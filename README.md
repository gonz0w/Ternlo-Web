# Ternlo-Web

A proposed first-party, HTML-first framework developed independently of
[Ternlo](https://github.com/gonz0w/Ternlo). Build pages with ordinary links
and forms, enforce permissions on the server and add JavaScript only where
it improves a working interaction. Shared libraries live in
[Ternlo Packages](https://github.com/gonz0w/Ternlo-Packages). Web owns browser
integration. The journal is deferred. Use standalone examples for verification.

**Design stage.** This repository contains the architecture, security requirements
and execution plan. There is no installable package or running service yet.

## Start here

Read the [design](docs/DESIGN.md), [security boundaries](SECURITY.md) and
[capability requests](docs/CAPABILITIES.md). The first design exercise is
[the browser contract](https://github.com/gonz0w/Ternlo-Web/issues/2).
Follow [project policy](PROJECT.md) and [contribution checks](CONTRIBUTING.md).

## Delivery outcomes

- [W1 · Browser foundation](https://github.com/gonz0w/Ternlo-Web/milestone/1) — A database-free example renders a safe accessible page and handles a form without JavaScript.
- [W2 · Data and interaction](https://github.com/gonz0w/Ternlo-Web/milestone/2) — A typed PostgreSQL example supports bounded pagination and optional HTML updates.
- [W3 · Identity and permissions](https://github.com/gonz0w/Ternlo-Web/milestone/3) — A protected write demonstrates revocable identity, scoped access and abuse controls.
- [W4 · Independent adoption](https://github.com/gonz0w/Ternlo-Web/milestone/4) — Two unrelated examples and reproducible checks establish package boundaries and documented support limits.

[GitHub Issues](https://github.com/gonz0w/Ternlo-Web/issues) holds current status,
dependencies, acceptance and handoffs. The [Agent Temper source record](.agent-temper/SOURCE.md)
documents the method and its separate license.

## License

Original work is licensed under the [BSD 3-Clause License](LICENSE).
