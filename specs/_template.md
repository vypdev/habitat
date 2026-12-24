# <Area or capability>

- Status: Draft
- Source baseline: <version and date>
- Catalog capability ID: <stable ID>
- Owners: <maintainers>
- Scope: <one sentence>
- Required review gates: <relevant gates>
- Open decisions: <link to the phase gates and relevant records>

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

## Product behavior and scope

Describe the actor, goal, entry point, visible result, and limitations. State
the current baseline and which behavior is proposed. Link the shared product
journey where appropriate.

## Contracts and state

Define the behavior, state transitions, and architecture boundaries for this
area. Cover relevant configuration, UX, authorization, privacy, compatibility,
recovery, retry, and operational limits. Link shared contracts instead of
copying them. Add a diagram and its text equivalent when it clarifies a flow.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <stable requirement ID> | <phase> | <observable behavior> | <evidence needed> |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <stable scenario ID> | <initial state> | <action or condition> | <observable result> |

Use MUST and MUST NOT for mandatory behavior, SHOULD for recommendations,
and MAY for options. Mark unresolved choices and verification status
explicitly. Include relevant success, failure, recovery, authorization,
and UI scenarios. Register ownership in the [capability catalog](catalog.json)
and connect requirements to the [verification plan](../docs/verification.md).
Link ADRs for architectural reasoning and the roadmap for unresolved
phase gates.
