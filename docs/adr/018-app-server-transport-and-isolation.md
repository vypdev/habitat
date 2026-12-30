# ADR-018 — App Server transport and isolation

- Status: Proposed; F0 isolation gate pending
- Basis: Habitat unified SDD 0.3.0-draft, 2026-12-24
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Security and privacy](../../specs/security-and-privacy.md)
- Placement and topology: superseded by [ADR-027](027-independent-agent-worker.md). This ADR continues to govern App Server transport and runtime isolation within the Agent Worker.

## Context

The Agent Worker processes sensitive sources and must have permission only for the current modeling task.

## Decision

Use private stdio for App Server control, official authentication,
a scoped architectural broker, and grants per turn. App Server and its
children run in the independent Agent Worker defined by ADR-027. Isolation
requires verified process environment, filesystem, network, IPC, and
auth-storage boundaries for every runtime tool and child.

## Consequences and verification

Keep the Agent Worker disabled until the [F0 isolation gate](../../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate) passes for the complete Core/HA Adapter plus Agent Worker topology. Qualify HAOS with its external worker and standalone Compose separately. No passing agent-isolation evidence is recorded yet. See the [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence) for remaining approval or evidence.

The local macOS `command/exec` probe found that a synthetic marker outside the
workspace could be read under both `workspaceWrite` and stricter `readOnly`
policies; the authenticated workspace-write run could also open the test
Codex auth file. Same-run host controls reached the HA root while tool-child
requests did not. The controlled loopback mock remained inconclusive. Process,
Unix-socket, and Docker-socket probes were denied on that host. These results
fail to establish the full required boundary and are not target qualification;
see [F0 validation](../f0-validation.md).

The pinned CLI accepts `features.shell_tool=false` and
`app-server --disable shell_tool` in configuration-only probes. This does not
prove that a live turn has no built-in file or process capability or that its
available tools are limited to the scoped broker.

The exact pinned CLI's experimental schema also exposes
`thread/start.permissions` when initialized with `experimentalApi: true`, and
returns `activePermissionProfile` in the thread response. A synthetic macOS
probe selected a named `f0-isolation` profile; its direct `command/exec`
child was denied synthetic outside-workspace and fake auth files, the App
Server PID, loopback HTTP, and Unix IPC, and had no injected HA-token names.
This gives effective denial evidence for those direct probes on the developer
host. The API is experimental; no live-turn built-in tool inventory, malicious
evidence attempt, HAOS or standalone Compose agent, or deployment launcher
has been qualified. This evidence does not change the proposed ADR status or
the requirement to keep the agent disabled until each target passes. See the
[schema overlay](../../spikes/f0/schemas/experimental/README.md) and
[recorded probe](../f0-validation.md#experimental-named-profile-on-macos).

A later authenticated lifecycle run kept `f0-isolation` active through
initialization, selected-model streaming, process restart/recovery, and
cancellation. Its command child could not open either the synthetic marker or
the temporary auth file. No MCP broker was registered for that turn, and the
cancelled turn produced no delta before interruption. This validates the
runtime path with the profile active, not a broker-only adversarial turn or
any target deployment. The result remains provisional; see the
[runtime record](../f0-validation.md#codex-app-server-runtime).

A local external-sandbox follow-up tested whether macOS Seatbelt could wrap
the App Server and all descendants in this managed host context. Both a
baseline profile and a profile denying reads of a synthetic marker failed
before their child commands started (`sandbox_apply: Operation not permitted`).
This gives no outer-boundary evidence and does not establish behavior on a
developer-controlled target. See the [reproduction and result](../../spikes/f0/README.md).

An ARM64 Compose follow-up using App Server's `externalSandbox` policy showed
that the container envelope removed synthetic HA-token names and omitted the
Docker socket, but it did not isolate a tool child from the App Server's
synthetic auth file, outside-workspace container marker, process, or local
Unix IPC. The container's no-network setting meant no real HA endpoint was
reachable; no target or agent pass is claimed. See the [recorded result](../../spikes/f0/artifacts/security-compose-external-arm64.json).

A no-model-turn probe connected the pinned App Server MCP client to the
synthetic stdio broker through the official CLI registration path. App Server
selected the experimental `f0-isolation` profile, discovered the five expected
tools, and returned typed proposal, validation, and clarification results. The
adapter still uses a fixed synthetic grant, so this verifies transport wiring
with the profile selected but not a per-turn grant handoff, broker-only model
turn, or target qualification. The stdio child could open a synthetic copy of
the temporary Codex auth file despite `CODEX_HOME` being absent from its
environment. No contents were read. This fails auth-storage isolation for the
MCP process path; do not enable this transport for an Agent Worker without a
verified process boundary. See [F0 validation](../f0-validation.md).

An ARM64 Compose security spike under OrbStack installed and started the
pinned CLI, but App Server failed closed before probes ran: bubblewrap could
not create user namespaces under the restricted container, and its command
requests reported a read-only filesystem error. The configuration was not
relaxed to bypass this failure. This does not qualify standalone Compose or
Supervisor/HAOS; see the [recorded result](../f0-validation.md#deployment-qualification-matrix).

A separate synthetic app-contract fixture version 0.1.4 passed fourteen
environment-name, fixed-peer/header-presence, non-root-child, parent and
container-init environment-file open-denial, `/data` persistence, and process
lifecycle checks in native ARM64 and emulated AMD64 containers on the OrbStack
daemon. The environment-file probe closes successful opens without reading
bytes. Version 0.1.2 was also installed on actual HAOS. The later 0.1.4
revalidation observed authenticated UI Ingress, direct-peer denial, marker
persistence across initial start, Supervisor restart, and stop/start, and an
allowlisted sample server child. It runs no App Server or agent and does not qualify standalone
Compose or the Habitat agent. See the [F0 record](../f0-validation.md#supervisor-contract-checks-and-remaining-target-work).

The 2026-12-26 review of the current Home Assistant app contract confirms an
app is one Supervisor-managed container. S6 overlay can supervise multiple
programs inside that container; it does not provide per-program container,
network, or IPC namespaces. All app containers join the shared internal
network with Core, Supervisor, and other apps, and exposed inter-app ports do
not have a separate permission check. Separate UIDs and files in one app are
not sufficient evidence for the F0 network and IPC boundary. Multiple
Supervisor apps would still share the internal network and have independent
Supervisor lifecycles. No Habitat package topology has passed these controls.
Maintainers must approve a topology or keep the agent unavailable on HAOS;
this documentation finding does not change the proposed status or waive the
F0 gate. See the [topology finding](../f0-validation.md#supervisor-app-topology-constraint-official-contract-review-2026-12-26),
[How apps work](https://contributors.home-assistant.io/apps/how-apps-work/),
[S6 overlay](https://contributors.home-assistant.io/apps/guides/s6-overlay/),
[runtime environment](https://contributors.home-assistant.io/apps/reference/environment/),
and [app communication](https://contributors.home-assistant.io/apps/guides/communication/).

The synthetic broker DTO projection now uses explicit nested allowlists for
architectural sources, floors, rooms, openings, walls, stairs, assets, and
instances. Unknown top-level data is omitted; unknown nested fields fail
closed. Local tests also exercise concurrent compare-and-swap, idempotency,
consent expiry, and revocation. An opt-in SQLite-backed F0 broker now persists
synthetic grants, consent, draft CAS, idempotency results, and clarifications;
its HTTP regression survives broker process restart and then denies calls
after host revocation. The latest 42/42 broker/HTTP/lifecycle tests passed on
OrbStack ARM64 with no network, including synthetic backup/restore and
orphan-grant revocation. This state adapter is not used by the authenticated
App Server integration or a Habitat runtime. The durability probe does not
change the App Server boundary result: the stdio MCP child still opened a synthetic
auth file. A later host bridge connects
experimental dynamic functions to the HTTP broker for one live synthetic
turn, as described below.

A later source-scope audit found that a grant for one synthetic floor source
could read the full two-floor draft, edit a wall on the ungranted floor, and
receive that floor's validation findings. Three regressions reproduced these
leaks. The F0 broker now exposes only floors whose complete declared source
set is in the grant, limits wall edits to the resulting projection, and scopes
validation findings the same way. All four regressions and the 79-test suite pass on the developer host (78 passed; one Linux-only kernel test skipped). This coarse floor-based spike does not
replace per-object evidence provenance in the product and is not target
qualification. The earlier authenticated App Server turn predates this change;
no new inference was run with the revised projection.

A separate synthetic SQLite job/attempt ledger now exercises the approved
three-attempt and cancellation/recovery contract across a child-process exit.
Its nine tests pass on the developer host and in the pinned OrbStack ARM64
image. It stores only lifecycle identifiers and state. One regression composes
it with the durable synthetic broker to revoke an actual persisted grant after
restart. Neither component is integrated with App Server jobs or product jobs,
so this does not change target qualification or the durable F1 job-store
decision.

The pinned CLI's remote Streamable HTTP MCP client connected to a separate
synthetic broker process on loopback. The no-model-turn probe passed the exact
five-tool catalog, typed draft/clarification results, validation, DTO
projection, and source-scope denial. With a static header in private
`CODEX_HOME/config.toml`, `command/exec` did not see the bearer environment
name and the `f0-isolation` profile denied opening the config file. The
negative-control env-bearer mode showed that its bearer name is inherited by
`command/exec`. Both processes shared one host account, so the broker could
still access private App Server files if compromised. These probes do not
prove a separate-identity boundary or target qualification. A separate ARM64
container attempt rendered a loopback-only/internal Compose configuration, but
runtime inspection did not confirm both network controls and stopped before
connecting App Server. No container isolation is claimed.

A later Darwin arm64 spike used the pinned runtime's experimental
`isolatedDynamicTools` startup policy. The thread response confirmed the
dynamic-only policy, and a live authenticated synthetic turn called exactly
the five architectural functions through a host bridge to the HTTP MCP broker.
The host issued a 180-second grant for the actual App Server thread and turn;
the broker returned a typed unpublished proposal, validation, and
clarification, denied an out-of-scope source, and denied calls after grant
revocation. The prompt included synthetic hostile evidence. This verifies the
model-visible tool allowlist and grant handoff on the developer Mac, but the
API is experimental, all processes shared one OS identity, and no live-turn
filesystem, process, network, IPC, or App Server auth-storage denial was
proven. A separate isolated thread also ended in terminal `interrupted` state
and revoked its grant, although no streamed delta arrived before the wait and
interrupt. HAOS and standalone Compose are not qualified. Keep the ADR proposed
and the agent disabled until the effective target boundaries and remaining
approvals pass. See the [isolated dynamic-turn result](../f0-validation.md#isolated-dynamic-tools-broker-turn).

A later synthetic Compose feasibility probe on the developer's OrbStack ARM64
daemon placed bridge, broker, and worker in separate containers under UIDs
1000, 1001, and 1002. Internal-only network segmentation, private synthetic
auth and broker storage, restricted bridge calls, and denials for worker
process-environment, network, and socket access passed 17 checks. The worker
exercised the five typed broker functions, but the probe did not launch Codex
App Server, a model, or an App Server child. It provides feasibility evidence
for a sidecar layout, not a resolution of the known MCP child failure or Linux
sandbox failure and not deployment qualification. The ADR remains proposed;
see the [recorded result](../f0-validation.md#separate-identity-feasibility-probe).

The maintainer identified that OrbStack ARM64 daemon as the standalone Compose
target. A separate no-auth/no-network smoke using the pinned App Server image
created an ephemeral thread with the five dynamic tool declarations and
reported `isolatedDynamicTools=true`; no model turn or child tool ran. App
Server stderr still reported that bubblewrap could not create user namespaces.
The latest cleanup closed stdin and waited, then sent SIGINT; App Server exited
with `-2`, without a clean exit. The pinned client protocol schema has no
shutdown request or exit notification. These checks do not qualify
the Habitat deployment or effective isolation on OrbStack. See the [Linux
smoke result](../f0-validation.md#linux-app-server-dynamic-only-smoke).

A later no-model Compose run on the same ARM64 daemon connected an ephemeral
App Server thread to a separate synthetic HTTP broker through the host bridge.
All five typed tools, source scope, proposal, validation, clarification, and
grant revocation passed; the broker had a separate UID, no host port, and an
internal-only network. An integrated worker follow-up started App Server
under worker UID 1002 with a synthetic auth marker in private hardened tmpfs
and passed 30 of 31 checks. The only failure was forced App Server shutdown
(exit `-9`). No tool or MCP child ran, so auth-storage isolation of App Server
descendants remains unproved.

A later no-model Compose probe registered the explicit Streamable HTTP MCP
endpoint `/mcp` without `isolatedDynamicTools`. App Server reported the
separate UID-1001 broker as connected, listed all five tools, and passed direct
synthetic broker calls for each. The run had no OpenAI auth, inference, or
egress; the bridge/App Server container ran as UID 1000 on internal networks.
The first probe used a fixed fixture grant. A durable follow-up registered a
random MCP session token by SHA-256, bound it to a thread-scoped synthetic
turn grant, and observed source-scope and post-revocation denials after the
five calls. App Server required SIGKILL after stdin EOF and SIGTERM (exit
`-9`). This is no-model remote-MCP transport and grant-binding evidence; it
does not qualify live model calls or graceful lifecycle. See the
[remote-MCP Compose
result](../../spikes/f0/artifacts/app-server-remote-mcp-compose-arm64.json).

The earlier authenticated catalog diagnostic issued one `model/list` RPC and
no inference; with the two-host proxy it recorded 26 denied `chatgpt.com:443`
attempts. After explicit approval, one synthetic turn used the exact three
allowed destinations `auth.openai.com:443`, `api.openai.com:443`, and
`chatgpt.com:443`. The turn completed and returned a delta with zero tool
calls, but the proxy denied 16 attempts to nine other hosts. A separate
one-call approval authorized a strict two-host `model/list` diagnostic; it
completed without creating a thread or starting inference and denied
`chatgpt.com:443`. One later three-host broker-turn probe was interrupted
before any tool call by nine denied `*.oaiusercontent.com:443` destinations.
After explicit grouped approval for exactly twelve TCP/443 hosts, one
OrbStack ARM64 turn completed on 2026-12-26T23:45Z. The model called all five
broker tools with synthetic hostile evidence; DTO scope, non-publication,
validation, clarification, out-of-scope denial, grant revocation, and
post-revocation denial passed. The proxy recorded zero denials, the auth copy
was removed, and App Server exited cleanly. The single-turn authorization is
consumed. This is a broker-turn slice only; it does not qualify child
isolation, streaming cancellation, recovery, workload budgets, HAOS, x64, or
an integrated deployment. Keep the ADR proposed and the agent disabled. See
the [sanitized run artifact](../../spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json)
and [OrbStack evidence matrix](../f0-validation.md#deployment-qualification-matrix).

A later no-model probe wrapped an actual App Server-launched MCP stdio child
with test-only Landlock/seccomp on the same ARM64 daemon. It denied selected
synthetic auth, parent `/proc`, process signaling/creation, `execve`, loopback
HTTP, and pathname Unix-socket access after positive controls. It exercised the
exact five typed broker tools, with no model or HA access. This narrows only the
observed child path for the wrapper; it does not qualify every built-in, a live
model turn, the standard App Server sandbox, or a Habitat deployment. The
unwrapped child failure and bubblewrap user-namespace denial remain. No ADR
decision changed; see the [sanitized artifact](../../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json).

A later ARM64 Compose WebSocket worker probe used worker UID 1002, bridge UID
1000, and broker UID 1001. App Server confirmed an ephemeral
`isolatedDynamicTools=true` thread and the exact five architectural tool
declarations. The dynamic-only worker now joins only `worker_net`; a real
synthetic broker health probe returned unreachable from the worker while the
dual-homed bridge completed grant-bound calls. The bridge passes synthetic
`item/tool/call` request envelopes through a handler bound to the thread/turn
grant and the typed broker client. No model-originated App Server callback,
turn, App Server-launched child, or real auth file was used; child-to-auth
storage isolation therefore remains unresolved. This supports sidecar
feasibility only and does not change the proposed ADR or enable the agent. See
the [worker result](../f0-validation.md#websocket-worker-and-separate-broker-feasibility-probe).

The spike's WebSocket JSON-RPC client dispatches `item/tool/call` through a
fail-closed callback bound to one thread and turn grant. Socket-pair regressions
cover callback correlation and terminal-event waiting; negative tests reject
unknown tools and mismatched thread/turn identifiers before calling the
broker. The no-model runner invokes synthetic request envelopes through the
same callback adapter and typed broker client. It did not receive an actual
App Server callback or start a model turn.

A remote-MCP WebSocket follow-up then used the same worker/broker identities
with an ephemeral private session token and the durable grant store. App
Server exposed the exact five remote tools; the bridge bound the session to a
thread-scoped synthetic grant, called all five methods, checked scope and
revocation, and observed zero App Server child processes and clean shutdown.
The runtime did not expose the configured server when
`isolatedDynamicTools=true`, so the passing remote-MCP run used `false` and
does not establish built-in capability isolation. It used no model turn,
official auth, real auth file, or HA data. This supports remote transport and
grant feasibility only; it does not change the proposed ADR or enable the
agent. The remote-MCP variant uses an explicit Compose override that attaches
the worker to the broker network; its health probe observed HTTP 200. The
latest 2026-12-26 no-model worker rerun measured 5,037.768 ms to thread
creation, 8.907 ms across five synthetic broker calls, and 170 ms App Server
CPU for those calls. RSS was sampled at 93,384 KiB before and 143,320 KiB
after. The runner now fails closed if post-tool worker status cannot be
collected; this rerun collected it and the worker exited cleanly. The
worker confirmed its mode-0400 synthetic auth marker existed in private tmpfs;
the distinct UID-1001 broker tried opening that exact worker path and received
`ENOENT` without reading bytes. Both no-model variants passed required checks,
observed zero App Server child processes, and cleaned up all containers and
networks. After the floor-scope fix, both variants also confirmed that model
projection and validation contained only `floor-ground`, while an attempted
edit to `wall-upper-01` and out-of-scope source evidence were denied. The
dynamic-only worker still could not reach the broker directly; the remote
variant intentionally could. These observations strengthen scoped sidecar
evidence but do not prove a model-originated turn or full target isolation and
are not workload budgets. See the
[worker result](../f0-validation.md#remote-mcp-with-separate-websocket-worker).

A disposable stable `0.180.0` package check used a proxy restricted to
`registry.npmjs.org:443` and did not use auth, model selection, inference, or
HA. On the fourth approved attempt, two later authorized repeats, and a
further explicitly approved repeat, the package installed, but
`codex --version` exited 1 without stdout. The latest install took
3,998.112 ms and used two allowed registry CONNECTs with no denied
destinations. That check used no auth, model list, turn, or inference. The
stderr classification
is unclassified, so no failure cause is inferred and the App Server protocol
check did not run. The project pin remains `0.180.0-alpha.5.1`; see the
[candidate result](../f0-validation.md#stable-codex-01800-candidate-check).

A bounded OrbStack ARM64 diagnostic confirmed the runtime's built-in seccomp
profile is active (`Seccomp: 2`) and `no-new-privileges` is set. Bubblewrap's
user-namespace request returned a permission error, while the corresponding
user-namespace sysctl paths were unavailable inside the container. The cause
cannot be attributed to a kernel setting or seccomp from this observation.
No policy or privilege was relaxed, and Linux sandbox qualification remains
blocked. See the [diagnostic record](../f0-validation.md#linux-app-server-dynamic-only-smoke)
and [sanitized artifact](../../spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json).

A later native x64 stable `0.180.0` outer-Bubblewrap probe confirmed another
independent failure. The direct built-in `command/exec` child inherited a
synthetic `ACCESS_TOKEN` marker supplied to App Server, and its grandchild did
not return a typed report. The synthetic MCP child and grandchild omitted the
marker and passed their selected checks. An environment filter can be tested
as a candidate mitigation, but it does not establish that children cannot
inspect a parent process environment or access the auth file. Keep the
Agent Worker disabled until all child paths pass the complete isolation gate.
See the [sanitized x64 result](../../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).

PR follow-up [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987)
confirmed that distinction on native Linux x64. `ignore_default_excludes =
false` removed the synthetic `ACCESS_TOKEN` name from the tested child
environments, but both the built-in child and MCP child could read the App
Server parent environment through procfs and observe the marker. The inner
Codex runtime sandbox and independent MCP Bubblewrap launcher were not enabled
in that test mode, so this is not evidence that either mechanism fails. It
does show that environment filtering alone is insufficient. The all-child
isolation gate remains **FAIL**. See the
[sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).

PR run [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722)
requested the normal `readOnly` policy for the built-in command, but no child
report returned; the RPC error was not safely classified in that run. The
unwrapped MCP child still read the App Server parent environment. This leaves
the Codex sandbox result unknown and the unwrapped MCP path failed. The probe
adds a fixed-category RPC error projection for the next run. See the
[sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).

PR follow-up [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079)
received a typed `readOnly` command result, but no parseable child report or
RPC error object. The synthetic MCP child still read the App Server parent
environment. This leaves the direct child result unexplained and keeps the
all-child gate **FAIL**. See the
[sanitized diagnostic](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).

PR run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023)
showed that setting `PR_SET_DUMPABLE=0` before Node exec did not protect the
App Server environment: Linux resets dumpability during ordinary `execve`,
and the MCP child still read the synthetic marker. This pre-exec wrapper is
not a usable fix. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).

PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790)
passed 214/215 tests with one macOS-only skip. Under outer Bubblewrap,
`readOnly` command/exec returned exit code 1, empty stdout, and stderr in the
fixed `sandbox_setup` category. The nested-Bubblewrap MCP launcher was
registered, but `thread/start` failed before MCP status or tool-call. The
thread-start cause was not safely classified and remains unknown. The direct
child probe failed and the nested MCP child's isolation was not exercised;
no provider auth, model, inference, or HA was used. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).

Follow-up run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081)
started the thread after delaying the synthetic auth file, but the
`readOnly` direct command still failed and App Server did not report the
nested Bubblewrap MCP server connected. No MCP tool-call or child report was
received, so this run does not qualify the nested child boundary. The launch
failure remains unclassified. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).

Run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313)
showed `runtimeStatus: failed` in a typed MCP status row after thread start.
That diagnostic did not read the schema's `toolsError` field, so it did not
identify the nested launcher cause. No MCP call or child report was received;
transport and isolation remain unqualified. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198108313.json).

PR run [52198666296](https://github.com/vypdev/habitat/actions/runs/52198666296)
reported MCP status `failed`, a nonempty `toolsError`, and zero tools. Its
fixed category remained `other_or_unspecified`, so no cause or child report
was established. The direct `readOnly` command continued to fail with
`sandbox_setup`; worker isolation remains **FAIL**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52198666296.json).

PR run [52199328150](https://github.com/vypdev/habitat/actions/runs/52199328150)
recorded only `bubblewrap` and `namespace` markers for the failed direct
command. The MCP row was `failed` with zero tools, and its nonempty
`toolsError` carried only a `connection` marker, still categorized
`other_or_unspecified`. No child report or tool-call occurred; runtime and
worker isolation remain unqualified. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52199328150.json).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
passed a separate stable `0.180.0` MCP-child slice with all five synthetic
tools and selected boundary checks. The Codex built-in `readOnly` command
still failed with `namespace_setup`, so the runtime's complete child-isolation
gate remains **FAIL**. No auth, model, inference, or HA was used. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

Follow-up PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
observed AppArmor enabled with user-namespace restriction `1`; host `unshare`
failed while system Bubblewrap and the custom MCP child passed. The active
profiles were unreadable, so this does not establish why the built-in command
failed `namespace_setup`. Runtime child isolation remains **FAIL**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) found that stable Codex `0.180.0`'s standalone `codex sandbox -- /usr/bin/true` and App Server built-in `readOnly` child both fail with safe `namespace_setup` markers and no child report. Its nested MCP status reported failure with zero tools, while direct system Bubblewrap and the custom MCP wrapper passed selected controls. The failure cause is not established, and the complete runtime child-isolation gate remains **FAIL**. No auth, model, inference, or HA was used. See the [sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

The later native x64 namespace matrix [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed direct and outer unprivileged Bubblewrap controls, then failed all seven nested variants with `namespace_setup`, including user namespace alone without proc. The exact errno and cause remain unknown; this diagnostic does not launch Codex or qualify its child boundaries. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [sanitized matrix](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

Manual native x64 diagnostic [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) passed direct and outer Bubblewrap controls but failed host and all seven nested user-namespace variants with `EPERM` / `user_namespace_permission_denied`. The host reported the AppArmor unprivileged user-namespace restriction, but its active profiles were unavailable, so this does not prove the cause of Codex `namespace_setup`. No Codex child ran. Keep the child-isolation gate **FAIL**; this diagnostic does not change the selected transport or qualify a deployment. See the [sanitized artifact](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json).

The approved alpha child attempt [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) started an ephemeral thread but the built-in child failed at `namespace_setup`; MCP returned failed with zero tools and no child report. This does not change the transport decision or qualify child isolation. Stable `0.180.0` remains pinned and R-SEC-02 remains **FAIL**. See the [sanitized artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json).
