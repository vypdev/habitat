# ADR-003 — Codex App Server runtime

- Status: Proposed; partial host proof, target qualification pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md)

## Context

Habitat needs conversation, planning, and tool execution without building a separate agent loop.

## Decision

Codex App Server is the initially selected runtime, subject to F0 qualification. Habitat manages lifecycle and domain authorization. App Server owns its internal execution loop. Typed internal MCP calls produce proposals for human review.

## Consequences and verification

Pin and verify the protocol, deployment behavior, and account eligibility during F0. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

The host-only F0 probe has now verified private stdio initialization, official
ChatGPT authentication, an eligible model turn with streamed deltas, and thread
recovery after restarting App Server. The first run did not produce a terminal
cancellation status within its probe window. A later authenticated run under
the experimental `f0-isolation` profile passed account/model checks, streamed
six deltas, recovered one completed turn after process restart, and observed
terminal cancellation status `interrupted`. No delta arrived before the
interrupt in that cancellation run. The official npm version history lists Linux
ARM64 and x64 variants for the pinned CLI release, and the upstream package
build script declares musl targets for both. A registry review on 2026-12-25
also found stable `0.180.0`. A disposable Linux ARM64 container installed the
exact npm package through a registry-only proxy, but `codex --version` exited 1
without stdout before App Server startup or protocol initialization. A further
approved repeat produced the same result; the failure classification remains
unresolved and the project pin has not changed. Target isolation,
license-notice review, and deployment qualification remain open. See [F0
validation](../f0-validation.md). This evidence does not change the proposed
status of this ADR.

An initial stable `0.180.0` no-auth/no-model MCP-child probe passed selected
typed-tool and Landlock/seccomp checks on OrbStack ARM64. A later batched
initialize/initialized attempt exited with zero JSON messages. The probe now
waits for the initialize response before sending `initialized`, and a
synthetic regression verifies this order. A subsequent run passed startup and
the five-tool MCP-child slice. This suggests probe sequencing may have
contributed to the earlier failure but does not prove causation; repeatability
of the corrected probe still needs another run.
The native x64 comparison still fails at MCP status before a child report, and
the unwrapped child probe previously opened a synthetic auth copy. The latest
x64 diagnostic reported a failed runtime, no tools, an empty child report,
and a sanitized handshake/transport error. A category-only log projection now
has local unit coverage, including tests against combining unrelated log
lines, but has not been rerun on native x64. The ARM64 result does not qualify
all built-ins, descendants, or a Habitat deployment, so it does not change the
provisional runtime pin. See the
[stable ARM64 result](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json)
and [x64 comparison](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).

The exact pinned binary generated a focused experimental schema overlay with
`app-server generate-json-schema --experimental`. It defines a named
`thread/start.permissions` selector and reports the active permission profile.
A synthetic local `f0-isolation` profile denied direct command probes for
filesystem, auth storage, process visibility, loopback network, and Unix IPC.
That result is limited to direct `command/exec` on the macOS developer host;
the authenticated lifecycle later confirmed the profile remained active and
the tool child could not open the temporary auth file. That turn had no broker
registered and does not establish a broker-only model turn or target
qualification. Keep the experimental profile provisional until adversarial
live-turn and deployment checks pass. See the [schema
hashes](../../spikes/f0/schemas/experimental/README.md) and [probe
result](../f0-validation.md#codex-app-server-runtime).

A separate direct App Server MCP probe under the same profile confirmed the
five synthetic broker tools but found the stdio MCP child could open a
synthetic copy of the Codex auth file. No contents were read. This fails
auth-storage isolation for that process path, so the lifecycle pass does not
qualify use of stdio MCP in an Agent Worker. The runtime remains provisional
and the agent stays disabled pending a verified boundary for all children.
