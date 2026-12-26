# ADR-023 — Architectural agent only

- Status: Selected in the source draft
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Home Assistant integration](../../specs/home-assistant-integration.md)

## Context

The Agent Worker needs architectural and catalog data to model the home. HA connections carry a separate authority.

## Decision

Scope Codex to evidence interpretation, geometry and semantic model proposals,
reusable assets, placement proposals, and conversational refinement.
The agent MUST operate through the architectural tool broker. It MUST NOT
query or control Home Assistant, read registry or live binding data,
access credentials or behavioral profiles, or publish revisions.
The application validates proposals and requires an authorized human for
publication. Users confirm bindings manually in the application.

## Consequences and verification

The [F0 gate](../../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate)
requires runtime evidence of environment allowlisting, process and
filesystem isolation, restricted network and IPC, no Docker socket, and
effective broker enforcement. Treat source content as untrusted. Private
evidence requires explicit scoped consent for egress. Keep the agent off
on any target that does not pass. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

The synthetic broker prototype validates scoped proposals and clarifications,
and deliberately exposes no publication operation. A direct no-model-turn
probe verified its stdio transport through App Server's MCP client with the
experimental `f0-isolation` profile selected, but the adapter still carries a
fixed synthetic grant and remains an in-memory spike, not a production
per-turn grant channel. The pinned generated App Server v2 schemas expose no
dedicated built-in tool allowlist field on thread or turn start. The pinned
CLI accepted `features.shell_tool=false` and the App Server
`--disable shell_tool` option. Direct command probes under the named profile
passed on the macOS developer host, but they do not establish a broker-only
live turn or target isolation. The App Server-launched stdio MCP child could
open the synthetic auth file, so the broker transport also fails the current
auth-storage isolation check. The malicious evidence scenario and target
qualification remain open; see [F0 validation](../f0-validation.md).

A developer-side unauthenticated Home Assistant WebSocket greeting exposed
only `auth_required` and Core version `2026.12.3`; no credential or household
data was sent or read. A separate read-only inspection of an existing UI
session confirmed HAOS on Home Assistant Green and its software versions. The
hardware overview was opened to identify the board; no entity state was read,
and no hardware-device entries were retained in the artifact. These
operator-side checks do not alter the agent boundary: the Agent Worker must
not access the HA API, registries, devices, states, credentials, bindings, or
profiles. See [F0 validation](../f0-validation.md).
