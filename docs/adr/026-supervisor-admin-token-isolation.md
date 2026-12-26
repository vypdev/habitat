# ADR-026 — Supervisor administrator token isolation

- Status: Proposed; F0 and F5 isolation evidence pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Security and privacy](../../specs/security-and-privacy.md), [Home Assistant integration](../../specs/home-assistant-integration.md)
- Agent Worker placement is defined by [ADR-027](027-independent-agent-worker.md); this ADR retains the HA credential boundary.

## Context

The Supervisor proxy credential has HA Core administrator privileges independently of the Habitat user's role.

## Decision

Treat `SUPERVISOR_TOKEN` as a Core administrator credential for the Core
proxy. Keep it only in the trusted backend adapter and enforce Habitat's
own role-based authorization. Build agent and worker environments by
explicit allowlist, excluding the token and all Home Assistant
credentials. The filesystem, process, network, and IPC boundaries MUST
also prevent indirect access. Use a narrower dedicated credential where
the verified Home Assistant contract supports the required read operations.

## Consequences and verification

Use synthetic markers for both deployment targets at the blocking
[F0 isolation gate](../../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate).
At F5, repeat isolation checks with the selected adapter and real deployment
credential configuration. The browser and Agent Worker MUST NOT obtain the
credential or reach its authority. See [F0 validation](../f0-validation.md)
and the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence)
for remaining evidence.

The local F0 App Server probe excluded synthetic HA-token names from its tool
child but failed filesystem isolation: the child read an outside-workspace
marker and, under `workspaceWrite`, opened the test Codex auth file. No real HA
credential was in that probe. On actual HAOS, the sample app launcher observed
`SUPERVISOR_TOKEN` and `HASSIO_TOKEN` names in its environment without reading
values, then started an allowlisted UID-1000 server child with none of ten
tested HA token names. This is sample-launcher evidence only; it does not
qualify App Server, an agent, or other child processes.

A later synthetic probe on the developer macOS host selected the experimental
`f0-isolation` profile. The App Server child had none of ten injected HA-token
names and could not open the synthetic outside-workspace marker or fake Codex
auth file; process, loopback HTTP, and Unix IPC probes were also denied. A
separate no-model-turn MCP probe selected that profile and exercised the five
scoped broker tools. These results cover the direct synthetic child checks
only. A later authenticated lifecycle under that profile confirmed that the
temporary auth file remained present but could not be opened by the App Server
command child; the child did not read auth contents. The same turn streamed
six deltas, recovered after process restart, and reported terminal cancellation
status `interrupted`. It had no broker registered and did not prove HAOS or
standalone agent isolation, live tool allowlisting, malicious-evidence
containment, or production credential separation. The decision remains
proposed.

The current Home Assistant app contract gives the sample app a
`SUPERVISOR_TOKEN` name even with API permissions disabled. The HAOS harness
confirmed that `homeassistant_api`, `hassio_api`, `auth_api`, and `docker_api`
being false did not remove the token names from its parent environment. A
separate direct request returned HTTP 403 while authenticated UI Ingress
returned 200. Its `/data` marker persisted across restart and stop/start.
The tested app contained no Habitat runtime or agent. The decision remains
proposed and its F0 isolation gate remains pending; see
[F0 validation](../f0-validation.md#supervisor-contract-checks-and-remaining-target-work).
See the official [app configuration reference](https://developers.home-assistant.io/docs/apps/configuration/),
[app communication guide](https://developers.home-assistant.io/docs/apps/communication/),
and [Ingress guide](https://contributors.home-assistant.io/apps/guides/ingress/).

Synthetic Compose harness 0.1.4 also denied read-only opens of the launcher
parent and container-init `/proc/<pid>/environ` files in native ARM64 and
emulated AMD64 runs. The probe closed successful opens without reading bytes.
On 2026-12-26, the HA Green sample app was updated and revalidated at 0.1.4:
Ingress returned 200, a direct peer returned 403, and the same environment-file
opens returned `EACCES`. The sample launcher's allowlisted UID-1000 child
omitted the tested HA-token names; its parent retained `SUPERVISOR_TOKEN` and
`HASSIO_TOKEN` names. This supplements package-contract evidence only; neither
HAOS run included App Server or an agent, so no target passes the F0 agent
isolation gate.

The named-profile MCP probe separately found that the App Server-launched
stdio broker child could open a synthetic copy of the Codex auth file. It did
not read the file contents, and `CODEX_HOME` was absent from its environment.
This process-path failure means the successful direct-command auth denial does
not establish auth-storage isolation for all tool children. The broker was not
used in an authenticated model turn; the F0 gate remains blocked. See the
[recorded MCP result](../f0-validation.md#broker-and-mcp-prototype).
