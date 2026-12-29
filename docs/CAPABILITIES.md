# Capability review across projects

Use the [journal consumer cases](https://github.com/gonz0w/Aethersys-Journal/issues/3)
to test the framework contract. The following M18 observations are design inputs.
Recheck against the accepted upstream revision before implementation.

| Consumer need | Observed constraint | Framework analysis | Upstream review |
| --- | --- | --- | --- |
| Public slug and HTML form response | The REST adapter binds numeric scopes and service identities and returns JSON. | [HTTP](https://github.com/gonz0w/Ternlo-Web/issues/3) | [Ternlo 2](https://github.com/gonz0w/Ternlo/issues/2) |
| Session issue and expiry | No general entropy and clock handles identified in the standard package inventory. | [Primitives](https://github.com/gonz0w/Ternlo-Web/issues/9) | [Ternlo 3](https://github.com/gonz0w/Ternlo/issues/3) |
| Visible articles and authorized writes | Checked SQL expects a pair of scopes and restricted types, comparisons and ordering. | [Queries](https://github.com/gonz0w/Ternlo-Web/issues/11) | [Ternlo 4](https://github.com/gonz0w/Ternlo/issues/4) |

## Routing a new gap

1. Reproduce on pinned inputs with the smallest fictional fixture. Include the
   expected result, actual behavior, source location and a rejection case.
2. Check application policy first, then public framework APIs, then runtime
   contracts. Keep feature choices in the journal and reusable helpers in Web.
3. Search both trackers including closed decisions. Link an existing request
   wherever possible. For a new language gap, the authorized lead files a
   review question in [Ternlo](https://github.com/gonz0w/Ternlo/issues) under
   its current triage rules. Link the consumer issue both ways. No upstream
   assignment, milestone, implementation demand or change to another checkout.
4. Ask for an existing path, separate proposal, deferral or decline. Identify
   affected consumers, compatibility needs and a safe alternative. Block only
   the affected step. Never bypass access controls to keep a demo moving.
5. Record the decision on the consumer issue. Verify the actual pinned package
   or runtime before treating a dependency as satisfied. A closed discussion
   alone proves no capability. Keep confidential reports on a private channel.
