# ADR-027 — Independent Agent Worker

- Status: OpenSSH selected as the Core-to-Worker transport; product integration and F0 qualification pending
- Date: 2026-12-26
- Related specifications: [Codex agent contract](../../specs/agent-contract.md), [Security and privacy](../../specs/security-and-privacy.md), [Deployment and operations](../../specs/deployment-and-operations.md), [Home Assistant integration](../../specs/home-assistant-integration.md), [HTTP API, jobs, and revisions](../../specs/api-and-jobs.md)
- Supersedes: the Agent Worker placement and deferral in [ADR-013](013-remote-worker-and-mobile-capture.md); it does not change ADR-013's mobile-capture deferral.

## Context

The F0 probes found that App Server-launched MCP children can open a
synthetic copy of App Server's private auth file. The experimental App Server
profile and outer Compose network boundary do not prove effective isolation
for all built-in tools and descendants. Linux bubblewrap fails in the
maintainer-confirmed OrbStack ARM64 environment. On a native x64 runner,
standalone bubblewrap hid a synthetic marker, but the pinned App Server's MCP
runtime reported `failed` before producing tools or a child-boundary report.
An x64 retry requesting the test-only Landlock/seccomp wrapper also failed
at MCP status without a child report. Neither result establishes App Server
child isolation. A stable Codex `0.180.0` comparison completed App Server
initialize and ephemeral thread startup, then failed at the same MCP status
stage without runtime status, tools, or a child report; this does not isolate
a version-specific cause. The sanitized result is recorded in
[`f0-validation.md`](../f0-validation.md) and
[`codex-stable-0.180.0-mcp-x64.json`](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).
On OrbStack ARM64, stable `0.180.0` later passed a no-auth/no-model synthetic
MCP-child slice with exact typed broker tools and selected Landlock/seccomp
denials. This is target-specific evidence and does not resolve the x64
failure, the earlier unwrapped auth-copy exposure, or full isolation. The
stable protocol startup also logged that bubblewrap cannot create user
namespaces in the test container. The earlier no-model x64 diagnostic recorded
a failed runtime, an empty child report, and a sanitized MCP handshake/transport
error without evidence of child denial. See
[`codex-stable-0.180.0-mcp-x64.json`](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json)
and the separate
[`codex-stable-0.180.0-mcp-arm64.json`](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json).
The previous native Linux x64 stable run
[52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226)
used the bounded JSON-field diagnostic: four temporary files and 132,978 bytes
were inspected, with no categories retained. It completed initialize and
ephemeral thread startup, then failed the MCP handshake with zero tools and no
child report. No child denial was observed, and the exact cause remains
unproven. A separate host bubblewrap marker control passed but does not show
that the runtime child used bubblewrap. The probe used no provider auth, model
selection, turn, inference, or HA. The one authorized retest
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
tested head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`, passed 161 of 162 unit
tests with one macOS skip, then failed stable `0.180.0` with no tools or child
report. The safe categories were `mcp_child_report_unavailable` and
`mcp_handshake_transport`; two log files / 50,738 bytes yielded no categories.
Neither run observed child denial. The retest used no provider auth, model
selection, turn, inference, or HA; no retry was made. The exact cause remains
unproven. See the
[`x64 retest artifact`](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).
The next manual native x64 dispatch enabled only the test-only Bubblewrap MCP
launcher. `bubblewrap 0.11.1` again hid a host-readable synthetic marker, but
the pinned alpha App Server failed before returning tools or a child report.
No child denial was observed, and no authentication, model, inference, or HA
was used. This confirms that standalone Bubblewrap availability does not
resolve the App Server MCP-child failure. See the
[`Bubblewrap-mode artifact`](../../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
Follow-up manual run `52119324812` passed 166/167 native x64 standard-library
tests with one macOS skip. Bubblewrap 0.11.1 again passed the standalone marker
control, while the exact direct launcher exited 127 without a child report and
the pinned alpha App Server returned zero tools and no MCP child report. The
direct probe had stderr capture disabled; the exit cause is unknown. No auth,
model, inference, or HA was used, cleanup completed, and runner process egress
was not isolated. This remains a failure and does not qualify the Worker. See
the [sanitized result](../../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
The next manual run `52121501710` passed 168/169 standard-library tests with
one macOS skip. Bubblewrap 0.11.1 passed the host marker control, but the
direct launcher still exited 127. Its 195 stderr bytes were projected to
`bwrap_error_unclassified` and removed; the App Server step was skipped. No
child-boundary evidence was produced. It used no auth, model, inference, or
HA, and cleanup completed. See the same artifact and
[run 52121501710](https://github.com/vypdev/habitat/actions/runs/52121501710).
The next dispatch `52122540332` passed 169/170 tests with one macOS skip.
Bubblewrap 0.11.1 again passed its host marker control, but the direct launcher
exited 127 with the identical 195-byte `bwrap_error_unclassified` projection.
The added namespace and payload-exec matchers did not identify the stderr;
App Server was skipped and no child boundary was observed. It used no auth,
model, inference, or HA. The failure remains unresolved.
An OrbStack follow-up ran the stable runtime in emulated Linux x86_64 userspace
and successfully registered the exact five synthetic MCP tools with protocol
networking disabled. It used Node `24.21.0`, did not use the F0 Worker wrapper,
and did not call tools. The result shows one environment where the handshake
works but does not establish native x64 compatibility, child isolation, or the
native runner's failure cause. See
[`codex-stable-0.180.0-mcp-emulated-x64.json`](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-emulated-x64.json).
An offline synthetic ARM64 smoke also passed the auth-copy status command for
private and absent file states with the cached Worker image. It did not
reproduce or explain the post-turn Docker exec failure, so the authenticated
turn remains failed at finalization. See
[`openssh-auth-copy-status-smoke-arm64.json`](../../spikes/f0/artifacts/openssh-auth-copy-status-smoke-arm64.json).
The probe's Docker errors now carry a fixed category, exit code, and auth-copy
phase, with no raw Docker output retained. Synthetic regressions cover the
diagnostic behavior; no authenticated turn was repeated and the original
finalization error remains unresolved.
The HAOS Supervisor app contract provides a shared app
network and one container per app; another app does not create the required
network boundary. A local agent in the same HAOS app as the trusted Home
Assistant adapter therefore has no passing F0 isolation evidence.

The product remains local-first and single-home. The trusted HA Adapter must
retain the only Home Assistant authority. The model and the human-approved
publication path remain in Core. App Server requires its official private
authentication storage, while the architectural broker must continue to
validate typed proposals and grants.

The exact stable `0.180.0` npm wrapper and native x64 package have a repeatable
locked package and bundled-notice metadata snapshot, including all 38 x64
manifest hashes and the bundled voice notice/license-file hashes. This is
runtime provenance evidence only; dependency closure, notice reconciliation,
redistribution review, and deployment support remain open. See the [sanitized
x64 inventory](../../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).

## Decision

Adopt one independent Agent Worker contract for both supported deployment
modes. Core owns home state, durable conversations and jobs, authorization,
consent, grants, the architectural broker, validation, and human publication.
The trusted HA Adapter alone owns Home Assistant credentials, routes,
registries, observations, and bindings. A bounded Geometry Worker has no HA
authority. The Agent Worker hosts the isolated Codex App Server runtime and
its private official authentication material; it receives only the minimum
consented architectural DTOs and short-lived scoped grants.

- **Supervisor/HAOS:** the Supervisor app hosts Core and the HA Adapter. The
  Agent Worker runs on a separate Linux host or VM. Do not place it in a
  second privileged Supervisor app. Keep an integrated HAOS agent disabled
  unless it is separately qualified later.
- **Standalone Compose:** Core/HA Adapter and Agent Worker use separate
  identities, private volumes, containers, and networks. Stronger VM
  isolation is supported. Do not use the Docker socket, host networking, or
  privileged shortcuts.
- **Shared worker contract:** Core initiates a private authenticated and
  encrypted channel to a paired worker. RPC is typed and scoped. Pairing is
  for one installation/home; grants expire and can be revoked. A worker
  cannot initiate arbitrary connections to Core, HA, or the LAN. Keep
  inference/authentication egress explicit and fail closed. Do not expand an
  egress allowlist without maintainer approval.
- **Transport:** use OpenSSH public-key authentication. Core pins the Worker
  host key and authenticates with an installation-specific client key. The
  Worker exposes only a forced command that starts App Server `--stdio`;
  disable passwords, root login, PTY, client-selected commands, all forwarding,
  and tunneling. Core carries only the versioned typed worker contract over
  that channel. SSH provides transport security and identity; it is not the
  Worker isolation boundary.
- App Server control and authentication remain private to the Agent Worker.
  The worker does not receive HA credentials, routes, inventory, bindings,
  backend database access, or unrestricted tools. The architectural broker
  mediates all model capabilities. Experimental runtime flags and reported
  tool inventories are evidence inputs, not security controls by themselves.
- Core persists conversation, job, grant, and proposal state. Upstream
  App Server thread IDs are runtime references, not durable authority. On
  disconnect or restart, revoke grants and reconcile the durable ledger.
  Never silently replay private evidence. An uncertain effect requires
  recovery before retry.
- If the Agent Worker is offline, disabled, or lacks approved egress, local
  editing, viewing, manual modeling, geometry, and catalog operations remain
  available. Show the agent as unavailable or paused.

The OpenSSH product transport is selected. Product Core/Worker integration,
pairing wire format, durable key lifecycle and recovery, supported worker
OS/runtime, exact egress destinations, resource budgets, and backup packaging
remain open. Do not add a cryptographic dependency for transport without a
separate justification and maintainer approval.

## OpenSSH transport validation and remaining work

The current WebSocket probe uses plain `ws://` and a synthetic capability
token on an internal Compose network. It proves protocol and bridge feasibility
only; it is not the selected private encrypted channel. The pinned runtime is
also exercised over `--stdio` by the existing F0 probes.

A separate PR-only native Linux x86_64 transport check passed on
`vypdev` run [52162842042](https://github.com/vypdev/habitat/actions/runs/52162842042)
using Ubuntu OpenSSH 10.2p1. It exercised effective sshd policy, host-key pin
and public-key authentication, forced-command replacement, incorrect-key and
incorrect-pin denial, PTY and forwarding denial, and temporary-resource
cleanup. The sanitized artifact is
[`openssh-transport-linux-x64-52162842042.json`](../../spikes/f0/artifacts/openssh-transport-linux-x64-52162842042.json).
This raises native x64 transport evidence only; it does not integrate the
product Core/Worker pair or establish SSH as an isolation boundary.

PR-only run [52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899)
repeated all 31 checks on native Linux x86_64 with Ubuntu OpenSSH
`1:10.2p1-2ubuntu3.8`. The standard-library suite passed 209/210 tests, with
one macOS-only skip. The sanitized report records host-key and client-key
rejection, forced-command replacement, PTY and forwarding denial, and
temporary-resource cleanup. Package provisioning occurred before the
loopback-only probe and package/host-key cleanup passed afterward. No provider
authentication, model catalog request, inference, or HA access occurred. This
remains transport behavior evidence without Habitat Core/Worker integration,
pairing persistence, network guard, or deployment qualification. See the
[run artifact](../../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).

PR synchronize runs [52177392195](https://github.com/vypdev/habitat/actions/runs/52177392195)
and [52178314364](https://github.com/vypdev/habitat/actions/runs/52178314364)
repeated all 31 native x64 transport checks against OpenSSH
`10.2p1-2ubuntu3.8`; the latter also verified the PR workflow after its
external Actions were pinned to immutable commit SHAs. The transport result
remains a test-only slice: it does not validate product pairing, durable key
recovery, worker isolation, provider egress, or either deployment topology.

The OrbStack ARM64 OpenSSH prototype validates the selected transport shape:
Core opens one non-interactive SSH connection to the paired worker, verifies a
pinned worker host key, and authenticates with an installation-specific client
key. A worker-side forced command launches only the configured App Server
`--stdio` entrypoint. Set `AuthenticationMethods publickey`,
`PasswordAuthentication no`, `KbdInteractiveAuthentication no`, and
`PermitRootLogin no`; validate the effective configuration with `sshd -t` and
`sshd -T`. Disable PTY, client-selected commands, agent/X11/TCP forwarding,
and tunneling; close the session on revocation or loss of the Core grant. Keep
the worker's network egress independently restricted. OpenSSH documents the
relevant forced-command and forwarding controls in its
[server configuration reference](https://man.openbsd.org/sshd_config).

Alpine's fixed OpenSSH server package revision for the 3.24 branch is
`10.3_p1-r2`; the previous revisions are not acceptable. The prototype uses
that already-installed package from the cached BuildKit image. It does not
install it into the existing F0 image. Alpine's advisory and security
tracker identify that revision as fixed for the 2026 password-authentication
bypass ([advisory](https://www.alpinelinux.org/posts/2026-11-05-openssh-password-authentication-bypass/),
[package status](https://security.alpinelinux.org/srcpkg/openssh)). Explicitly
disabling password authentication remains required for this prototype.

This selection reuses the already exercised App Server stdio protocol and
avoids exposing an App Server TCP listener. A test-only SQLite pairing
registry exercises one-time code scope, key-generation CAS, and revocation.
A test-only session coordinator removes new-session authorization, persists
pairing revocation, and closes every registered channel; it also closes
channels when pairing storage is unavailable. Twelve unit tests cover those
transitions. Neither component is integrated with product Core or Worker
updates. Durable key recovery, package and license review for the client and
server on each target, exact worker image support, integrated grant-revocation
lifecycle tests, and proof that SSH cannot expose any other worker command or
forwarding path remain open.
It also does not replace filesystem, process, network, IPC, auth-storage, or
tool-child isolation. The existing synthetic WebSocket bridge remains useful
for protocol evidence but is not the transport proposal.

The maintainer approved a synthetic no-model OpenSSH prototype on OrbStack
ARM64 on 2026-12-26. It sends only App Server `initialize`/`initialized` over
a host-key-pinned public-key SSH stdio session and checks the forced command
and disabled forwarding controls. It uses cached package `10.3_p1-r2`; it
does not add a product dependency or qualify a deployment. A reachable
synthetic Core TCP control accepted a Worker-originated marker on the shared
internal Docker bridge, so that initial topology failed the Core-only network
initiation requirement. See the [F0 validation
record](../f0-validation.md#deployment-qualification-matrix).

A plain shared Docker bridge is not a directionality control. For the selected
SSH channel, the topology-specific network policy must block new Worker-originated
connections to Core, HA, and the LAN while preserving the Core-initiated SSH
session and separately approved auth/inference egress. Verify the denials
against reachable synthetic controls on each deployment target. The current
SSH server/client pair does not provide that policy by itself. Two built-in
OrbStack bridge variants were also tested: separate internal bridges blocked
Core-to-Worker as well, and a shared bridge with inter-container communication
disabled still allowed Worker-to-Core while Core could not reach the Worker
port. OrbStack did not report the requested ICC setting in
`docker network inspect`. See the
[directionality artifact](../../spikes/f0/artifacts/openssh-network-directionality-arm64.json).

A later no-model ARM64 prototype added a separate network-guard sidecar with
only `NET_ADMIN`; the Worker shared its network namespace without that
capability. IPv4 and IPv6 input, output, and forward policies were
default-drop before Worker creation and after guard restart. Temporary
exact-destination exceptions confirmed reachability of synthetic Core, HA,
LAN, and internal DNS controls, then were removed before denial checks. Direct and
DNS-resolved connections to the synthetic controls and link-local metadata
were denied. Guard failure kept Worker egress blocked; restart reinstalled
policy and required Worker restart into the guarded namespace. Core's pinned
SSH stdio session still initialized the pinned App Server. Neither the Worker
UID nor its container root context could change the rules.

The latest no-model rerun rotated both synthetic keys. After the Worker host
key changed, Core rejected the old host-key pin and connected only after its
known-host entry was updated. Replacing the synthetic installation client key
rejected the old key, accepted the replacement, and denied new sessions after
removal. Key removal by itself did not close an established session. A
test-only pairing coordinator then removed new-session authorization, persisted
pairing revocation, and closed its registered active channel; the reconnect
was denied. Unit tests cover stale generations and closure during a pairing
storage failure. A separate synthetic durable broker grant revocation denied
broker calls, closed the SSH channel, and marked the job `interrupted`. A
storage-failure case still closed the channel and left a `cancel_requested`
ledger barrier that rejected retry. This did not use product Core or cancel a
streaming turn, and it did not test durable key recovery. This remains a
test-only policy candidate on OrbStack ARM64. The pairing registry persisted
only a code digest and recorded private state-file modes. Product pairing
coordination, durable recovery, external provider DNS and egress, either
integrated deployment, and isolation of all App Server tools remain open.
See the [sanitized F0 result](../../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).

A focused Darwin ARM64 / Python 3.14.6 rerun on 2026-12-30 passed 13 pairing
tests. Reopening its synthetic SQLite registry recovered the rotated Core and
Worker public keys and regenerated the known-hosts and forced-command entries;
revocation remained effective after another reopen. This adds test-adapter
public-state persistence evidence only. It does not demonstrate private-key
recovery, product Core integration, or deployment qualification, and does not
change this ADR's selected transport or F0 status. See the [F0 validation
record](../f0-validation.md#pairing-registry-reopen-regression-2026-12-30).

A separate no-auth/no-model direct-process probe on OrbStack ARM64 stacked
Landlock ABI 10 and seccomp before `exec` of the pinned native App Server.
The App Server could not open a synthetic auth marker, `fork` returned
`EPERM`, the allowlisted environment survived, and no process children
appeared. Reachable parent positive controls opened the synthetic marker and
created/reaped a child. App Server initialized, denied a synthetic built-in
`command/exec` request for `/bin/true` with a permission error, and exited 0
on stdin EOF. No `thread/start`, model identifier, auth, inference, or HA RPC
was sent; the exact five broker names were checked only as a local fixture.
This narrow smoke passes, but does not qualify every built-in or tool child,
model-originated calls, or a production sandbox. See the
[sanitized process result](../../spikes/f0/artifacts/app-server-process-sandbox-arm64.json).

On 2026-12-27, the ARM64 OpenSSH prototype applied Landlock ABI 10 and seccomp
in its forced-command launcher, then `exec`'d the pinned native App Server in
the same process. The combined no-auth/no-model probe passed 107 checks. It
observed an allowlisted environment, denied a synthetic auth marker outside
the runtime tree, denied process creation and a synthetic `command/exec` RPC,
and preserved the Core-initiated SSH stdio session and network-guard tests.
It also started an ephemeral dynamic-only thread with exactly five typed
broker schemas. A Core callback dispatcher has unit coverage for the stdio
request/response path, scoped grants, expiry, and revocation. No App
Server-originated `item/tool/call` was observed, so live broker dispatch over
SSH remains unqualified. Python 3.14.11 and libffi were copied from the exact
pinned Codex image with matching file hashes. Codex still emitted a bubblewrap
availability warning; the kernel policy denied child process creation. This
path intentionally does not launch MCP or built-in command children. It does
not demonstrate a live model-originated broker call, provider egress, or a
supported deployment. It narrows the process boundary failure without closing
F0. See the
[integrated transport and sandbox result](../../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).

A local ARM64 rerun on commit `41df35688890b2e79fc3e6f6e5600453349bb500`
passed 109/109 no-auth checks for the SSH/App Server startup and close path,
pairing and key rotation/revocation, guard failure/restart, synthetic network
controls, and a dynamic-only thread with the five typed broker schemas. The
first attempt hit a Docker CLI pthread-creation failure while checking one
synthetic marker; cleanup completed, and one rerun with `GOMAXPROCS=2` passed.
No auth, model listing, inference, HA, provider egress, or package download
occurred. Landlock/seccomp still blocks child creation, and Bubblewrap remains
unavailable in the Worker PATH. This adds test-only transport evidence but
does not qualify tool/MCP children, durable product pairing, or deployment.
See the [run-specific artifact](../../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).

The corrected ARM64 preflight on 2026-12-28 preserved this boundary in the
test-only guard slice: IPv4/IPv6 default-DROP was present before Worker start
and after guard failure/restart; peer and DNS-resolved SSRF controls stayed
blocked, and IPv6 was disabled on the internal network. The Worker had no
`NET_ADMIN`, Docker socket, or privileged mode. This does not qualify provider
egress, product Core integration, or a supported deployment. See the
[corrected run artifact](../../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).

A later explicitly approved single synthetic turn did traverse the final
forced-command OpenSSH Worker. It completed in 15,084.116 ms, invoked the five
declared Core callbacks in order, and recorded zero denied CONNECTs under the
exact twelve-host policy. The artifact does not establish the proposal, DTO,
validation, or clarification assertions: the probe stored direct broker
dictionaries, then incorrectly read them as MCP `structuredContent`
envelopes. A standard-library regression now verifies result normalization,
and a later one-turn authorization was used on 2026-12-27. The corrected
single run completed in 17,286.733 ms and all 18 semantic checks passed: the
exact five tools, typed unpublished proposal, grant-limited validation,
clarification, hostile synthetic evidence, and revocation/denial. No CONNECT
was denied under the exact twelve-host policy. The whole probe still reports
failure because a post-turn Docker exec in the auth-copy inspection failed
without a classified reason; all temporary containers and networks were
removed. This proves one semantic synthetic broker turn over the prototype,
not the complete F0 gate. No further inference is authorized. See the
[corrected-turn artifact](../../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json),
[earlier turn artifact](../../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64.json),
and [current F0 gate](../f0-validation.md#deployment-qualification-matrix).

The current 119-test synthetic suite passed on OrbStack ARM64: 118 passed and
the macOS raster test was skipped. Earlier native Linux x64 run
[52063815419](https://github.com/vypdev/habitat/actions/runs/52063815419)
passed 132 of 133 tests with one macOS raster skip. Latest native Linux x64 run
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
tested PR #1 head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`: 161 of 162
standard-library tests passed, with one macOS-only skip. Stable Codex `0.180.0`
failed before child evidence with no tools, an empty child report, and safe
categories `mcp_child_report_unavailable` / `mcp_handshake_transport`. The
standalone bubblewrap 0.11.1 marker probe passed; direct `unshare` exited 1.
The host controls do not establish that the runtime child used bubblewrap. The
runner was native Linux x86_64 on an AMD Ryzen 7 7730U and exposed no cgroup
resource limits. This does not resolve the runtime MCP failure, qualify every
built-in/MCP child, or qualify a deployment. See the [x64 retest artifact]
(../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).

A separate native x64 probe installed the exact pinned alpha from the
committed npm lock in runner temp and passed stdio `initialize`/`initialized`
in 188.618 ms without auth, model, or HA RPCs. It did not enforce process-level
egress or establish CPU-baseline support.
See the [sanitized x64 protocol result](../../spikes/f0/artifacts/app-server-protocol-startup-linux-x64.json).

The exact alpha wrapper and six optional platform aliases now have a committed
npm lockfile with integrity metadata. A no-network ARM64 initialize-only run
installed through `npm ci`, matched the wrapper and native binary against the
existing image inventory, and passed stdio initialization. The pinned image's
45 installed Alpine package records also passed an exact inventory check.
This does not make the Dockerfile rebuild reproducible or close license,
redistribution, x64, full-isolation, or deployment gates. See the [locked
runtime evidence](../../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json)
and [APK inventory check](../../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json).

OpenSSH is selected as the product transport based on the synthetic transport,
key-rotation, forced-command, and channel checks. This is an architecture
decision, not a qualification result. Product typed-RPC integration, pairing
and revocation lifecycle, safe reconnect, worker egress, child isolation, and
both deployment topologies remain blocking F0 evidence. Reopen this decision
only if product integration or either target disproves the tested OpenSSH
assumptions.

Manual diagnostic [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276)
isolated the sampled native x64 Bubblewrap failure to nested namespace setup:
the direct system probe and an unprivileged outer Bubblewrap boundary passed,
then an inner Bubblewrap exited 1 with the sanitized category
`namespace_setup` and 210 stderr bytes. The outer child had empty effective
capabilities. This does not establish that AppArmor is causal, does not run
Codex, and supplies no built-in/MCP isolation evidence. OpenSSH remains the
selected transport, while product pairing and both deployment qualifications
remain open.

## Consequences and verification

This changes F0 qualification from an embedded agent inside each target to an
integrated Core/HA Adapter plus external Agent Worker on HAOS, and separate
Compose services on the standalone target. It does not qualify either
topology. The known OrbStack ARM64 worker probes are no-model sidecar
feasibility evidence only; they do not prove all built-in capabilities,
MCP-child auth-storage denial, live model-originated calls, or the approved
deployment contract. The sample HAOS harness is packaging evidence only.

Before enabling an Agent Worker, demonstrate reachable positive controls and
effective filesystem, process, network, IPC, auth-storage, built-in-tool, and
MCP-child denials on the actual target. Exercise the exact five architectural
tools in an authenticated synthetic turn, typed DTO scope, consent, per-turn
grant expiry/revocation, CAS, clarification, validation, cancellation, and
recovery. No HA data or service call may enter the agent path. Qualify native
architectures only where claimed. A failed target remains disabled.

Define and verify one-time pairing, identity replacement, revocation,
reconnect, offline UX, cancellation, backup/restore, and recovery semantics
before release. Core backups exclude worker private keys, App Server auth,
and all HA credentials. Restoring Core revokes active grants and requires
worker identity verification or re-pairing. Worker credentials are backed up
and recovered separately under the selected credential policy.

A later native Linux x64 no-wrapper probe [52136652944](https://github.com/vypdev/habitat/actions/runs/52136652944)
used the pinned `codex-cli 0.180.0-alpha.5.1` with `--no-model` and again
received `mcp_handshake_transport`, zero tools, and no child report. This
confirms that the observed handshake failure does not require a model field;
it does not establish a child boundary. The runtime and deployment decision
remain unqualified. See the [sanitized follow-up](../../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).

The implementation and all deployment gates remain incomplete. See the
[F0 validation record](../f0-validation.md), [phase gates](../roadmap.md#decisions-that-require-approval-or-evidence), and [verification matrix](../verification.md).

A later manual native x64 probe [52139625450](https://github.com/vypdev/habitat/actions/runs/52139625450)
passed App Server MCP startup under the test-only Landlock/seccomp wrapper
after `/usr/bin/python3` was selected for the child. It observed ABI 8, the
exact five synthetic tools, and selected child denials with reachable local
HTTP and Unix-socket controls. This does not establish the production Worker
policy, all built-ins or descendants, process-level runner egress, or either
deployment topology. The unwrapped child auth-file leak remains unresolved;
the Agent Worker remains disabled. See the
[sanitized result](../../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).

The stable Codex `0.180.0` follow-up [52141050276](https://github.com/vypdev/habitat/actions/runs/52141050276)
also passed the no-auth/no-model MCP-child slice under the test-only
Landlock/seccomp wrapper after explicitly selecting `/usr/bin/python3` for
the child. This confirms the earlier wrapped handshake failure was caused by
the child interpreter path in this test configuration. It does not resolve
the unwrapped auth-file leak or the distinct nested Bubblewrap failure, and
does not qualify the production Worker policy, all built-ins/descendants, or
either deployment topology. See the
[stable x64 artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

Manual native x64 run [52144642652](https://github.com/vypdev/habitat/actions/runs/52144642652)
then passed the test-only Bubblewrap MCP-child integration: App Server
connected the exact five synthetic tools, and the child report passed all 12
recorded boundary checks, including same-sandbox descendant isolation. The
parent-side report also confirmed both local positive controls were used only
before confinement. This supports Bubblewrap
as a viable test-only MCP-child launcher on that runner. It does not validate
OpenSSH with Bubblewrap in a product Worker, prove all built-ins or children,
constrain runner egress, or qualify HAOS or standalone Compose. The full F0
isolation gate remains **FAIL**. See the
[sanitized x64 artifact](../../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json).

Follow-up manual run [52149058285](https://github.com/vypdev/habitat/actions/runs/52149058285)
passed this test-only Bubblewrap MCP-child integration with stable Codex
`0.180.0` on native Linux x64. App Server connected all five synthetic tools;
all 10 child checks and 13 Bubblewrap controls passed, including a same-sandbox
descendant, synthetic auth denial, and IPv4/IPv6 denial inside the child. No
auth, model selection, inference, or HA was used. This shows stable `0.180.0`
can complete this no-model child path under Bubblewrap; it does not identify
the causes of the earlier handshake failures. Runner process egress was not
isolated. The unwrapped
auth-file leak, built-in and complete child isolation, product policy, and
both deployment topologies remain unqualified; F0 stays **NO-GO**. See the
[stable Bubblewrap artifact](../../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json).

Manual run [52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
then passed stable Codex `0.180.0` initialize-only startup inside outer
Bubblewrap `0.11.1` on native Linux x64. Synthetic host auth/file, PID, IPv4,
IPv6, and Unix controls were reachable before confinement and denied inside;
the App Server had the minimal environment and inherited separate user, mount,
PID, network, IPC, and UTS namespaces with only loopback. `initialize` and
`initialized` completed in 97.341 ms and the process exited 0. No auth, account,
model, thread, turn, tool, inference, or HA RPC occurred. This adds a test-only
process-startup pass to the separate five-tool MCP-child pass above. Neither
proves every built-in or descendant, product egress policy, or either deployment
topology. The unwrapped auth-file leak remains; F0 is **NO-GO**. See the
[sanitized startup artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

Manual run [52168106368](https://github.com/vypdev/habitat/actions/runs/52168106368)
extended the native x64 test-only outer Bubblewrap boundary to a direct
`command/exec` child and an App Server-launched synthetic stdio MCP child; each
started a descendant. Host-positive synthetic auth/file/PID/IPv4/IPv6/Unix
controls were denied in both paths, and environment allowlists, DNS and Docker
socket absence, empty effective capabilities, and inherited namespaces passed.
The direct command requested `dangerFullAccess` only inside the outer test
boundary. One synthetic MCP tool-call RPC was sent; no provider auth, model
catalog, inference, or HA was used. This is PASS evidence for these selected
test paths, not for all built-ins/MCP descendants or a product Worker. It does
not resolve the unwrapped auth-file exposure, qualify product egress, or pass
either deployment topology. The isolation gate and F0 remain **NO-GO**. See
the [sanitized child artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52168106368.json).

A local OrbStack Linux ARM64 Compose rerun used stable Codex `0.180.0` from
the committed candidate lock (SHA-256
`fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`) with
Node `24.20.0`, npm `11.19.0`, and `npm ci --ignore-scripts`. The App Server
initialized, registered all five synthetic broker tools, and passed selected
Landlock/seccomp child denials for auth, filesystem, process, network, and IPC.
Only three `registry.npmjs.org:443` CONNECTs were allowed, with none denied;
cleanup left no project containers or networks. The 2026-12-27 rerun measured
77.547 ms for the initialize RPC, 10,158.846 ms to MCP readiness, peak CPU at 108.59%,
and peak memory at 639,002,214 bytes under limits of two cores, 805,306,368
bytes, and 64 PIDs. App Server logged that its built-in Bubblewrap could not
create user namespaces; the test-only Landlock/seccomp wrapper enforced the
observed child denials. No auth, model turn, inference, real HA, or household
data was used. This is PASS evidence for a locked ARM64 no-model test slice;
it does not resolve the unwrapped auth-file exposure or qualify every
built-in/MCP child, product egress, or a supported deployment. The lock's
Apache-2.0 metadata is not legal review or redistribution approval. See the
[sanitized ARM64 artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

Follow-up native x64 run
[52183814778](https://github.com/vypdev/habitat/actions/runs/52183814778)
used the exact committed stable `0.180.0` lock and passed selected direct
`command/exec` and synthetic MCP child/grandchild checks under outer Bubblewrap
`0.11.1`. It made no authenticated or model RPC and did not isolate runner
process egress. This does not resolve the unwrapped synthetic auth-file
exposure or qualify all built-ins and descendants. A read-only probe from the
user-provided HA Green session found its candidate worker hostname and TCP 22
reachable and observed a stable Ed25519 key over two scans. Manual run
[52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222)
compared that fingerprint to the current native x64 runner's local Ed25519
host key and found a match. No SSH login occurred. This correlates the current
endpoint key with the runner but does not verify persistence across restart,
perform Core host-key pinning, or qualify an installed Worker. HAOS external
Worker deployment remains open. See
the [sanitized x64 artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52183814778.json)
and [HA reachability artifact](../../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json).

Manual stable `0.180.0` run [52188851418](https://github.com/vypdev/habitat/actions/runs/52188851418)
supersedes the earlier selected x64 built-in environment pass for the tested
case. With a fixed synthetic `ACCESS_TOKEN` marker supplied to App Server, the
built-in `command/exec` child inherited that variable, and the attempted
grandchild did not return a typed report. The MCP child and grandchild omitted
the variable and passed their selected checks. Other reported process,
filesystem, network, IPC, namespace, and capability checks passed under the
outer test Bubblewrap boundary. No provider auth, model, inference, or HA was
used. The x64 built-in environment gate is **FAIL**; the earlier unwrapped
auth-file exposure remains unresolved, so no deployment passes F0. See the
[sanitized failure artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-builtin-stable-x64-52188851418.json).

PR follow-up [52190720987](https://github.com/vypdev/habitat/actions/runs/52190720987)
showed that Codex's temporary environment filter removes the marker from
child environments but does not hide the App Server parent environment: both
the direct built-in child and the MCP child read it through procfs. This test
used the outer Bubblewrap boundary, not the normal Codex child sandbox or an
independent MCP launcher. It fails the filter-only approach without deciding
whether those separate boundaries can pass. The independent Worker remains
disabled pending process and auth-storage isolation for every child path. See
the [sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-parent-env-stable-x64-52190720987.json).

PR run [52191539722](https://github.com/vypdev/habitat/actions/runs/52191539722)
requested the stable Codex `readOnly` sandbox for the direct built-in child,
but no typed child report returned; that run did not retain a safe RPC error
category. The unwrapped synthetic MCP child still read the App Server parent
environment through procfs. This does not establish a failure of Codex's
normal sandbox because the cause is unknown, but the unwrapped MCP path itself
failed the parent-environment check. The next probe records only a fixed error
category. No deployment passes F0. See the
[sanitized result](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-stable-x64-52191539722.json).

PR follow-up [52192171079](https://github.com/vypdev/habitat/actions/runs/52192171079)
received a typed `readOnly` command result but no parseable child report or
RPC error object. The synthetic MCP child still read the App Server parent
environment through procfs. This does not identify the direct-command failure
cause and leaves worker isolation **FAIL**. See the
[sanitized diagnostic](../../spikes/f0/artifacts/app-server-outer-bwrap-readonly-diagnostic-stable-x64-52192171079.json).

PR run [52193435023](https://github.com/vypdev/habitat/actions/runs/52193435023)
tested `PR_SET_DUMPABLE=0` before Node exec. It did not prevent the App Server
parent environment from being read, which is consistent with Linux resetting
dumpability on ordinary `execve`. The synthetic MCP child still saw the
marker, so worker isolation remains **FAIL**. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-predumpable-stable-x64-52193435023.json).

PR run [52195303790](https://github.com/vypdev/habitat/actions/runs/52195303790)
registered a nested-Bubblewrap MCP command but failed during stable Codex
`0.180.0` `thread/start`, before any MCP status or tool-call. Its `readOnly`
direct command returned exit code 1 with `sandbox_setup`-classified stderr.
Because the thread-start response was not safely classified, the cause remains
unknown; this run supplies no nested MCP isolation evidence and keeps the
Worker disabled. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52195303790.json).

Follow-up run [52197334081](https://github.com/vypdev/habitat/actions/runs/52197334081)
started an ephemeral thread after delaying the synthetic auth file, but still
failed the `readOnly` built-in child and did not report the nested MCP server
connected. No MCP tool-call or child report occurred. This leaves the
all-child isolation gate **FAIL** and the Agent Worker disabled. See the
[sanitized artifact](../../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52197334081.json).

Run [52198108313](https://github.com/vypdev/habitat/actions/runs/52198108313)
started the synthetic thread but received MCP status `failed`. The probe did
not inspect `toolsError`, and no MCP tool-call or child report was received.
The Worker isolation gate remains **FAIL** and the Agent Worker stays disabled.
See the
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

PR run [52211693982](https://github.com/vypdev/habitat/actions/runs/52211693982) refined the native x64 stable-runtime diagnosis. Stable Codex `0.180.0` direct sandbox startup passed, and both a built-in `command/exec` child and a synthetic Bubblewrap MCP child were reached. The built-in child could still read synthetic host/auth controls and shared host namespaces. The MCP child denied selected controls but failed environment allowlisting and descendant reporting. This keeps the child-isolation decision unqualified and the Agent Worker disabled; see the [sanitized result](../../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52211693982.json).

PR synchronize run [52213020128](https://github.com/vypdev/habitat/actions/runs/52213020128) repeated the same native x64 result on the updated PR head: the built-in child exposed synthetic host/auth controls, and the Bubblewrap MCP child failed its environment and descendant checks. It confirms the diagnostic is reproducible with the current probe; it does not qualify isolation or change ADR-027's gate. See the [run-specific sanitized result](../../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52213020128.json).

PR run [52214589289](https://github.com/vypdev/habitat/actions/runs/52214589289) confirmed the nested test-only Bubblewrap MCP child and descendant pass selected synthetic boundary checks after the probe allowed only `PWD` matching its current directory and `CODEX_SANDBOX_NETWORK_DISABLED=1`. The direct App Server built-in child still read synthetic auth and host files and shared host namespaces. No supported runtime boundary is qualified; see the [sanitized artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-direct-host-child-x64-52214589289.json).

The exact stable `0.180.0` protocol review found that `command/exec`'s stable
`sandboxPolicy` does not express restricted read roots: its deserializer rejects
the legacy `readOnly.access=restricted` shape and points callers to permission
profiles. The runtime's `command/exec.permissionProfile` property is marked
experimental, and the committed stable `CommandExecParams` schema does not
contain it. This contract finding does not prove a specific runtime failure
cause or qualify the built-in boundary. Until a supported, independently
enforced child policy passes the full synthetic matrix, the Agent Worker remains
disabled. See the [security SDD](../../specs/security-and-privacy.md#f0-deployment-topology-and-isolation-gate)
and the [tagged 0.180.0 contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/src/protocol/v2/permissions.rs).

Native x64 PR run [52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
selected the experimental `f0-isolation` profile with stable Codex `0.180.0`.
Host IPv4, IPv6, and Unix-socket positive controls were reachable, but the
built-in child exited 1 before reporting any observation. Its 186 stderr bytes
were retained only as the fixed `bubblewrap_setup` category. This confirms the
experimental profile does not currently provide a usable built-in child on
this runner; it does not identify a more specific cause. No provider auth,
model listing, inference, HA, or external request occurred. Worker isolation
remains **FAIL**, F0 **NO-GO**, and the Agent Worker stays disabled. See the
[sanitized artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).
Same-run diagnostics found AppArmor enabled with unreadable profiles, an
unprivileged user-namespace restriction, system Bubblewrap `0.11.1`, a passing
system Bubblewrap namespace-marker control, and a failing separate
unprivileged user-namespace probe. This is consistent with a Bubblewrap
prerequisite failure but does not prove causation. The tagged [Codex Linux
sandbox notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe Bubblewrap and user-namespace requirements. No host policy was
changed.

Upstream status was rechecked on 2026-12-28. The high-UID report in Codex
[#71275](https://github.com/openai/codex/issues/71275) remains in Backlog, and
the runner's identity-map evidence does not match that report's trigger.
Codex [#48681](https://github.com/openai/codex/issues/48681) remains open; its
nested Bubblewrap/AppArmor symptoms are a plausible comparison, not a proven
cause on `vypdev`. The latest stable package remains `0.180.0`, while the
upstream release page lists `0.181.0-alpha` builds. No alpha was substituted:
there is no evidence that one fixes this failure, and changing the pinned
runtime requires maintainer approval and a separate qualification run.

Follow-up PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
passed 237 standard-library checks (236 passed, one macOS-only skip) and all
31 native x64 loopback OpenSSH checks. Its redacted UID/GID classes and full
identity maps rule out the high-UID condition described by upstream Codex
issue #71275 on this runner. Stable Codex `0.180.0` still failed before
producing a built-in child report both directly and under outer Bubblewrap;
the custom Bubblewrap MCP child passed only selected controls. The direct
probe also observed that App Server remained in host namespaces. Both
HA-to-runner SSH jobs were skipped, so no SSH session or external Worker was
tested. No provider auth, model listing, inference, or HA request occurred,
and runner process egress was not isolated. The nested namespace failure's
cause remains unconfirmed. This strengthens the native transport and
diagnostic evidence but leaves built-in isolation **FAIL**, HAOS worker
transport blocked, and F0 **NO-GO**. See the
[sanitized artifact](../../spikes/f0/artifacts/f0-pr-52233882086.json).

The native OrbStack ARM64 stable-runtime diagnostic on 2026-12-28 reproduced
namespace setup failure without an outer Bubblewrap harness. Exact stable
`0.180.0` package installation and App Server initialize passed, but
`codex sandbox -- /usr/bin/true` and the built-in `command/exec` child failed
with `namespace_setup`; no child report was produced, and the synthetic MCP
server status was `failed`. The App Server remained in the same namespaces as
the container probe process. The test used only a synthetic auth marker and a
proxy permitting `registry.npmjs.org:443`; no provider auth, model listing,
inference, or HA was used. This confirms the built-in isolation failure on
ARM64 as well as native x64. See the [sanitized ARM64 result](../../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json).

The following PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220)
passed the native x64 suite and loopback OpenSSH checks, but stable Codex
`0.180.0` again failed to report a built-in child under outer Bubblewrap with
`namespace_setup`. The dynamic-only thread and separate custom MCP Bubblewrap
child passed selected controls; neither satisfies the complete built-in and
all-descendant isolation requirement. HA-to-runner SSH jobs were skipped. Keep
the Worker disabled and F0 **NO-GO**. See the [sanitized run
artifact](../../spikes/f0/artifacts/f0-pr-52238443220.json).

### F0 follow-up: HA-to-runner attempt (2026-12-28)

The first approved HA Green-to-runner attempt stopped during runtime installation because the runner job had no `npm` in its PATH (exit 127). The temporary sshd was not started; no SSH session or App Server RPC occurred. HA Terminal confirmed removal of the one-use key files. The PR-only workflow now sets up Node 24.20.0 before installing the locked runtime. This tooling failure is not evidence for or against the transport design. The follow-up attempt and current connectivity result are recorded below. The independent Worker decision and deployment qualification remain provisional and open. See the [sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).

The temporary SSH probe launcher now atomically claims its one allowed forced
command before starting Bubblewrap; later invocations exit before App Server
startup. Seven focused unit tests passed on macOS ARM64/Python 3.14.6, including
an eight-process concurrent claim check with exactly one winner. No sshd
session was run after this change, so the result does not qualify one-time SSH
execution or change the ADR's provisional status.

The follow-up manual workflow [52244929689](https://github.com/vypdev/habitat/actions/runs/52244929689)
set up Node 24.20.0, installed the locked stable Codex `0.180.0`, and started
the bounded listener on the native x64 `vypdev` runner. HA Terminal observed
`ubuntu.runner:2222` closed and received no host key, so it did not invoke SSH
or send App Server RPC. The workflow was canceled at 5m08s; the runner runtime
cleanup step passed, and HA confirmed that the ephemeral key files were absent
and port 2222 was closed. This leaves the HAOS transport gate **BLOCKED** for
unresolved connectivity; it provides no pass or fail evidence about the SSH
protocol itself. See the [sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-02.json).

Manual run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170)
passed its native x64 synthetic suite and installed the pinned runtime. The
temporary server failed the local port-2222 bind preflight with
`temporary_ssh_port_unavailable`, before sshd started. HA made no connection
and no SSH or App Server RPC occurred. Runner cleanup passed; HA Terminal
removed the one-use key pair and confirmed port 2222 closed. The result leaves
HAOS transport **BLOCKED** and does not qualify or disprove OpenSSH. See the
[sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).

PR run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217)
later performed a bind-only snapshot on native x64: port 2222 was in use and
port 2223 was bindable. Both sockets closed immediately; there was no listener,
HA connection, or SSH session. This clarifies the current runner port state but
does not prove HA reachability or the exact cause of the earlier manual bind
failure. The HAOS transport gate remains **BLOCKED**; the sanitized result is
in the [port preflight artifact](../../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json).

Manual run [52258431457](https://github.com/vypdev/habitat/actions/runs/52258431457)
again failed its local bind preflight on port 2222, this time with the fixed
category `temporary_ssh_port_in_use`. The locked runtime installed and runner
cleanup passed; `sshd` never started. HA Terminal removed its one-use key pair
and confirmed the port closed. This does not test SSH authentication or App
Server RPC. The HAOS transport gate remains **BLOCKED**; see the
[sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-04.json).

After the 2222 bind conflict, the probe source briefly targeted port 2223,
which the bind-only x64 snapshot found available. The maintainer later
authorized one bounded no-auth attempt on `ubuntu.runner:2222`, so the harness
and manual input used 2222 for run
[52268906659](https://github.com/vypdev/habitat/actions/runs/52268906659).
The runner again failed its local bind preflight with
`temporary_ssh_port_in_use`; `sshd` did not start and HA sent no SSH or App
Server RPC. HA removed both one-use key files and confirmed the port closed.
That attempt left HAOS transport qualification **BLOCKED**; this historical
status statement does not replace the later OpenSSH architecture decision.
See the [sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-05.json).

Manual run [52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359)
enabled only a bind-and-close preflight on native x64. Port 2222 was in use and
2223 was locally bindable on the selected runner instance; the SSH and identity
jobs were skipped, and no listener or remote connection was created. This does
not establish HA reachability or stable availability across the runner group.
HAOS transport qualification remains **BLOCKED** pending a successful
authorized session and the other F0 gates. See the [sanitized preflight
artifact](../../spikes/f0/artifacts/runner-ssh-port-preflight-20261228-manual-02.json).

The same concurrent one-session claim regression passed in native Linux x64 PR
run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823).
The HA-only job was skipped and no SSH session was opened; this does not promote
the transport from a provisional decision to a deployment-qualified result.

Native x64 PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849)
again passed the synthetic suite and all 31 local OpenSSH checks. Stable
Codex `0.180.0` dynamic-only startup and selected custom MCP controls passed,
but the built-in child failed before a report with `namespace_setup`. The
runner again reported AppArmor enabled, unprivileged user namespaces
restricted, and unreadable AppArmor profiles. The nested-Bubblewrap/AppArmor
connection remains unconfirmed; no host policy changed. HA-to-runner jobs were
skipped and runner egress was not isolated. This does not change the selected
transport decision or close the child-isolation and deployment gates. See the
[sanitized run record](../../spikes/f0/artifacts/f0-pr-52247920849.json).

A separate x64 runner comparison covered four observed names: runs 52238443220,
52241284230, 52243320823, and 52247920849 on `ubuntu-runner-1` through
`ubuntu-runner-4`. All four recorded the same AppArmor/user-namespace settings
and the same stable built-in `namespace_setup` failure before a child report.
This shows repeatability across the sampled instances, not that those names
exhaust the runner group or that AppArmor is the direct cause. No host policy
changed. The complete worker isolation gate remains **FAIL**. See the
[sanitized comparison](../../spikes/f0/artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json).

Source review of the exact stable `rust-v0.180.0` tag confirms that its
filesystem-restricted command sandbox depends on Bubblewrap and seccomp; the
documented legacy Landlock mode cannot isolate App Server Unix sockets. This
does not identify the cause of the nested Bubblewrap failure on the sampled
runners and does not make the test-only Landlock wrapper a qualifying
substitute. Keep the integrated Worker disabled and the isolation decision
open. See the [tagged upstream sandbox contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md).

A disposable OrbStack Ubuntu 24.04.5 ARM64 VM subsequently passed stable
`0.180.0` initialize-only stdio startup and selected `codex sandbox` checks for
local TCP denial, outside-workspace write denial, and a same-sandbox
descendant. A direct no-inference App Server `command/exec` child under
`readOnly` could not
pass a `kill -0` probe against its parent PID or reach a
reachable-before-confinement synthetic loopback listener, but read a synthetic
`auth.json` outside its workspace and inherited
a synthetic `OPENAI_API_KEY` environment marker. The VM's available user
namespaces distinguish it from the sampled x64 runner host prerequisites, but
do not explain their failure. This is not a complete App Server/MCP child
matrix or deployment pass; credential isolation fails. Keep the F0 isolation
gate **NO-GO** and the Agent Worker disabled. See the
[sanitized VM artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-orbstack-vm-arm64-20261228.json).

### Default profile credential follow-up (2026-12-28)

A separate no-auth ARM64 App Server probe configured `f0-isolation` as the ordinary default permission profile, extended `:read-only`, and denied the complete synthetic `CODEX_HOME` tree. It launched the server with only `CODEX_HOME`, `HOME`, `LANG`, and `PATH`, without an experimental initialize capability, a thread profile selector, or a command sandbox override. One direct `command/exec` child exited successfully, could not read the synthetic `auth.json`, and did not receive a synthetic provider-key environment variable. The checked-in reproducer then passed on that disposable VM with Codex `0.180.0`, Node `24.20.0`, and Bubblewrap `0.9.0`. This is a targeted direct-child improvement over the known explicit `sandboxPolicy: readOnly` leak; it does not establish MCP descendant behavior or change this ADR's pending integration and F0 qualification status. See the [sanitized result](../../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json) and [reproducer](../../spikes/f0/codex_stable_default_profile_auth_probe.py).

The same checked-in probe passed on native Linux x86_64 in manual workflow [52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945) with locked stable Codex `0.180.0`, Node `24.20.0`, Python `3.11.17`, and Bubblewrap `0.11.1`. The 252-test synthetic suite passed with one macOS-only skip; the probe's active default profile was `f0-isolation` and its direct child could not read the synthetic auth file. Runner egress was not isolated and HA jobs were skipped. This adds native x64 direct-child evidence only; it does not establish MCP descendants or change this ADR's pending integration and F0 qualification status. See the [sanitized x64 result](../../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json).

A later ARM64 matrix ran the checked-in App Server probe under test-only outer Bubblewrap. The default profile denied the synthetic `CODEX_HOME/auth.json`; the direct command child and descendant, plus a synthetic MCP child and descendant, passed their selected filesystem, process, network, IPC, environment, and token-name checks. The MCP status was connected with one synthetic tool. A child could read its parent procfs environment, so this is evidence that the parent environment was allowlisted and contained no observed `ACCESS_TOKEN` or HA-token names, not evidence that procfs reads are denied. No authenticated provider turn or HA request occurred. The stable x64 matrix is separately recorded as a failed `thread/start` diagnostic before child launch. These results do not alter the selected OpenSSH architecture or qualify any deployment; the Agent Worker remains disabled and F0 remains **NO-GO**. See the [ARM64 matrix artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json) and [validation record](../f0-validation.md).

The final native x64 attempt returned typed RPC `-32603 / namespace_setup` at `thread/start` after its synthetic suite passed; no thread or child started. The single approved HA Green-to-runner SSH attempt stopped at the occupied runner port `2222`, before listener startup, host-key pinning, authentication, or App Server initialization; cleanup removed the ephemeral HA key files. This is not transport qualification. OpenSSH remains the selected candidate, pending a successful end-to-end transport and the remaining isolation and deployment gates. Keep the Worker disabled and F0 **NO-GO**. See the [x64 artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52293348565.json) and [HA attempt artifact](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-06.json).

A 2026-12-28 OrbStack ARM64 container diagnostic tested Bubblewrap `0.12.0` in the pinned F0 image under Docker `29.8.2`. The default seccomp profile denied user-namespace creation. Temporary syscall allowances enabled a minimal run without proc, but Bubblewrap could not mount proc even when seccomp or AppArmor was individually unconfined. The cause remains unresolved; these profiles are diagnostic only. This does not change the OpenSSH candidate or qualify standalone Compose. See the [sanitized diagnostic](../../spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

Kernel procfs rules and Bubblewrap issue #738 remain plausible explanations for the separate OrbStack proc-mount denial. The latest x64 matrix also failed user namespace alone without proc, and its sanitized mount summary found none of the seven checked proc overmounts. Outer procfs masking therefore cannot explain the shared x64 failure; the exact operation and errno remain unknown. Do not use `unmask=ALL`, bind outer procfs into the Worker, or relax host policy. A dedicated Linux VM remains an in-scope qualification path if nested-container isolation cannot satisfy the kernel checks; it is not a deployment decision. See the [kernel restrictions](https://www.kernel.org/doc/html/latest/filesystems/proc.html#mount-restrictions), [upstream issue](https://github.com/containers/bubblewrap/issues/738), and [latest matrix](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

The renewed one-shot HA Green-to-runner run [52305523546](https://github.com/vypdev/habitat/actions/runs/52305523546) passed its 259-test native x64 synthetic suite but failed the local port-2222 bind preflight with `temporary_ssh_port_in_use`. `sshd` did not start; no host key was scanned or pinned and no SSH/App Server session occurred. Runtime cleanup passed and HA Terminal removed the ephemeral client key pair. OpenSSH remains the selected candidate, while the HAOS external-worker transport is still **BLOCKED** and F0 **NO-GO**. See the [sanitized attempt record](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-07.json).

The explicitly approved follow-up [52323225106](https://github.com/vypdev/habitat/actions/runs/52323225106) hit the same occupied port `2222` before `sshd` startup. HA made no SSH connection or App Server RPC; the one-use key files and runner runtime were cleaned up. This consumes that approval and does not qualify the Core-to-Worker transport. Stable Codex `0.180.0` x64 dispatch [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) initialized App Server but failed at `thread/start` with `namespace_setup`, before any child report. Exact stable-to-alpha source comparison found upstream `0eeaeab` in the alpha `bwrap.rs`, a plausible but unverified connection to the namespace failure. The alpha was not run; the project pin and selected OpenSSH decision are unchanged. Keep HAOS transport **BLOCKED**, R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See [F0 validation](../f0-validation.md).

Manual no-auth diagnostic [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed direct Bubblewrap and the outer unprivileged boundary on native Linux x86_64, then failed all seven nested variants with `namespace_setup`, including user namespace alone without proc. The exact errno remains unknown. This does not establish the cause of the stable runtime's earlier `thread/start` failure or qualify any App Server child. The x64 Worker isolation gate remains **FAIL**. See the [sanitized matrix](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

The latest HA Green-to-runner attempt [52332556081](https://github.com/vypdev/habitat/actions/runs/52332556081) was cancelled while queued before runner assignment or step startup. It established no endpoint, SSH session, or App Server RPC; HA Terminal confirmed the one-use key files were removed and port `2222` closed. That one-shot authorization is consumed. OpenSSH remains the selected transport candidate, while HAOS transport and deployment qualification remain **BLOCKED**. See the [sanitized attempt](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-09.json).

The exact stable `0.180.0` App Server default schemas were generated from the committed npm candidate lock and matched the 335 checked-in default JSON schema files byte-for-byte. Schema version drift is not the observed x64 `namespace_setup` issue. The four experimental overlay files were not compared, and this result does not qualify runtime isolation. See the [sanitized comparison](../../spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

The follow-up HA Green-to-runner attempt [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed the 271-test native x64 suite with one macOS-only skip and installed locked stable Codex `0.180.0`. The endpoint failed closed at its port-`2222` bind preflight (`temporary_ssh_port_in_use`) before `sshd` startup. HA did not connect to the occupied port, receive a host key, authenticate, or send an App Server RPC. The runner runtime cleanup passed; HA Terminal removed its one-use private and public key files. The workflow log exposed only the ephemeral public key through environment debug output. This is not transport qualification. OpenSSH remains the selected candidate, while HAOS transport remains **BLOCKED**, R-SEC-02 **FAIL**, the Worker disabled, and F0 **NO-GO**. See the [sanitized attempt](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

### Evidence update (2026-12-29)

Native x64 run [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) later passed a bounded Codex `0.181.0-alpha.33` startup probe: `initialize`, `initialized`, and `thread/start` only, with the five synthetic broker schemas and selected outer Bubblewrap checks. No provider auth, model catalog, turn, tool child, or HA request occurred; runner process egress was not isolated. This does not explain stable `0.180.0`'s `namespace_setup` failure or change the stable project pin.

On native ARM64, a later stable `0.180.0` probe under test-only outer Bubblewrap passed selected built-in and synthetic MCP child/grandchild checks and one direct synthetic MCP tool call. The earlier explicit `readOnly` auth-file/environment exposure remains a failure for that tested path. The pass does not establish all built-ins or descendants, a model-originated broker turn, product guard integration, or deployment qualification. OpenSSH remains the selected transport architecture; product Core/Worker integration, native x64 child isolation, HAOS transport, and both deployment gates remain open. The Worker stays disabled and F0 remains **NO-GO**. See the [alpha artifact](../../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json), [ARM64 child artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json), and [F0 validation](../f0-validation.md).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual native x64 run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed the 282-test synthetic suite and one separately approved startup probe for Codex `0.181.0-alpha.33`. The probe sent only initialize, initialized, and ephemeral thread/start, supplied the five synthetic broker schemas, and passed 41 selected outer-Bubblewrap checks. No provider authentication, model catalog, turn, tool child, HA request, or household data was used; runner process egress was not isolated. The HA SSH and other optional jobs were skipped. OpenSSH remains the selected architecture, while HAOS transport and the complete isolation and deployment gates remain **BLOCKED/FAIL**; the stable `0.180.0` pin is unchanged and F0 remains **NO-GO**. See the [sanitized artifact](../../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json).

Manual stable x64 follow-up [52627455548](https://github.com/vypdev/habitat/actions/runs/52627455548) passed all 282 native Linux x64 synthetic tests and started stable Codex `0.180.0` plus an ephemeral dynamic-only thread under outer Bubblewrap. The `readOnly` built-in `command/exec` failed with `namespace_setup` before producing a child report, while nested MCP status was failed with zero tools. No provider auth, model catalog, turn, inference, or HA access occurred; runner process egress was not isolated. This is **FAIL** evidence for the tested built-in/MCP path and does not identify the exact Bubblewrap operation or establish child isolation. R-SEC-02 remains **FAIL**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).

The stable x64 `namespace_setup` failure now has a concrete upstream lead. Commit [`0eeaeab`](https://github.com/openai/codex/commit/0eeaeabf4ced1aa1cc7c82bb8c6176ea6311c671), present in the `0.181.0-alpha.33` sandbox source but absent from `0.180.0`, adds guarded handling for missing `deny_read` mask paths that the caller cannot create. This is consistent with the alpha startup passes and stable failure, but the exact path and errno were not captured, stable run 52325691325 and alpha run 52591229626 both recorded ubuntu-runner-3, while later alpha run 52613192760 recorded ubuntu-runner-2. The same-runner-name observation is not a controlled same-host A/B: no host fingerprint or matched environment snapshot was captured, and no exact failing path or errno was recorded. It does not prove causation or qualify child isolation. It does not change the selected OpenSSH architecture or the blocked HAOS/deployment gates. See the [source comparison artifact](../../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

### Stable ARM64 image lock smoke (2026-12-29)

A separate local OrbStack ARM64 image build pins stable Codex `0.180.0`, its ARM64 npm package, Node `24.20.0`, the base image digest, and all 45 installed Alpine package versions. Two clean builds produced the same image config digest. The image passed the synthetic suite and initialize/initialized-only App Server stdio under `network=none`, read-only root, dropped capabilities, and a non-root UID. It did not run a model or child process. This makes the locked ARM64 startup slice repeatable; it does not qualify the Worker isolation, the OpenSSH/Core integration, or either deployment. Native x64 built-in child isolation remains **FAIL**, HAOS remains **BLOCKED**, and the Worker remains disabled. See the [image artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json) and [F0 validation](../f0-validation.md).

A stable Codex `0.180.0` ARM64 OpenSSH prototype follow-up passed 109 selected synthetic transport, pairing/revocation, guard, and process-sandbox checks after correcting a stale nested package path. The forced stdio channel initialized and started an ephemeral dynamic-only thread with the five broker schemas; `command/exec` was denied. The guard blocked synthetic Core/HA/LAN and SSRF paths through failure and restart and kept IPv6 disabled. No model turn, provider auth, actual HA, or provider egress occurred. This reinforces the selected OpenSSH transport architecture for the tested prototype; it is not product Core integration, full child isolation, or deployment qualification. R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and the Worker remains disabled. See the [sanitized result](../../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json).

### Evidence update (2026-12-30)

The latest HA Green-to-runner attempt [52646163859](https://github.com/vypdev/habitat/actions/runs/52646163859) passed the native x64 synthetic suite, then opened a temporary listener on `ubuntu.runner:2223` for 360 seconds. HA Terminal reported `HOST_KEY_SCAN_FAILED` after the deadline; the cause remains unknown. No SSH session or App Server RPC occurred, and temporary runner and HA probe state were removed. This is blocked reachability evidence, not a pass or an OpenSSH protocol failure. A new run-specific authorization is required before another one-shot attempt. OpenSSH remains selected, while HAOS transport and the complete deployment gates remain **BLOCKED/FAIL**; keep the Worker disabled. See the [sanitized attempt](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-01.json).

### F0 status update (2026-12-30)

Manual run [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) passed the native x64 synthetic suite, while its native ARM64 Compose job stopped at preflight because `docker` was not found on the runner. No image, Compose workload, App Server RPC, provider authentication, inference, or HA request occurred. The result is **BLOCKED** environment evidence; it does not change the selected OpenSSH architecture or qualify a deployment. Stable x64 built-in child isolation remains **FAIL**, HAOS remains **BLOCKED**, and the Worker remains disabled. See the [current gate matrix](../f0-validation.md#f0-gate-status-by-target) and [sanitized run artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

## Latest native x64 qualification evidence (2026-12-30)

The alpha startup-only run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955) passed initialize, initialized, and ephemeral thread/start with the five synthetic broker schemas, but launched no tool child. A separate diagnostic [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) passed direct and outer Bubblewrap controls and failed all seven nested variants with the sanitized user-namespace permission category. AppArmor's unprivileged namespace restriction was present on that sampled runner; the causal relationship to Codex's stable namespace_setup failure remains unconfirmed. This does not change the selected OpenSSH transport architecture or qualify its product integration, child isolation, or either deployment. Keep the Worker disabled and F0 **NO-GO**. See [F0 validation](../f0-validation.md), the [alpha startup artifact](../../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json), and the [namespace diagnostic](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json).

An offline runtime metadata reconciliation matched the stable ARM64 candidate's
45 APK name/version entries to the existing license inventory and the stable
npm lock digest to the native x64 inventory. This evidence does not establish a
reproducible image build or approve dependencies or redistribution. It leaves
the transport decision unchanged and does not close any F0 isolation or
deployment gate. See the [sanitized reconciliation](../../spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json).

Manual suite-only run [52667559053](https://github.com/vypdev/habitat/actions/runs/52667559053) passed 286 of 287 native x64 synthetic tests, with one macOS-only skip. All optional runtime, alpha, HA, and SSH probes were skipped. This does not change the transport decision or qualify child isolation or either deployment; keep the Agent Worker disabled and F0 **NO-GO**. See [F0 validation](../f0-validation.md) and the [sanitized run artifact](../../spikes/f0/artifacts/f0-unit-suite-linux-x64-52667559053.json).

Read-only `ha supervisor info` reported Supervisor `2026.12.4` / `aarch64`,
healthy and supported, with no Supervisor update available. The existing UI
inventory records HAOS `18.4` and Core `2026.12.3` (latest listed `2026.12.4`).
This confirms target metadata only, not a Worker session, RPC, guard, or
isolation behavior. HAOS remains **BLOCKED** for F0; keep the Worker disabled.
See the [existing UI inventory](../../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json)
and [sanitized Supervisor follow-up](../../spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json).

Manual alpha run [52670350955](https://github.com/vypdev/habitat/actions/runs/52670350955)
passed one bounded native x64 `0.181.0-alpha.33` initialize/initialized/thread-start
probe and all 41 selected outer-Bubblewrap checks. It sent no model turn and
started no tool child; runner process egress was not isolated during package
retrieval. This does not change the stable `0.180.0` pin or qualify complete
child isolation, product integration, standalone Compose, or HAOS. Keep the
Worker disabled and F0 **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

Manual run [52671821429](https://github.com/vypdev/habitat/actions/runs/52671821429)
then passed the native x64 synthetic suite and started the approved temporary
listener at `ubuntu.runner:2223`. HA DNS resolution succeeded, but the bounded
TCP check failed and `ssh-keyscan` received no host key. No SSH session or
App Server RPC occurred; runner and HA temporary state were removed. The
OpenSSH architecture choice is unchanged, and this attempt does not qualify
the external Worker or HAOS deployment. HAOS remains **BLOCKED**, R-SEC-02
**FAIL**, and F0 **NO-GO**. See the [sanitized attempt](../../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261230-02.json).

Manual alpha child probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) then started an ephemeral thread under outer Bubblewrap, but built-in `command/exec` exited 1 at `namespace_setup`; MCP status was failed with zero tools and no child/grandchild report. This does not qualify the alpha or resolve the stable child failure, and it does not change the selected OpenSSH architecture. Stable `0.180.0` stays pinned, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json).

Manual alpha child run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) on native Linux x64 started an ephemeral thread, but the built-in child failed with `namespace_setup`; MCP status was failed with zero tools and no child or grandchild report. The synthetic suite passed and package inventory verified, while provider authentication, model catalog, turn, HA, and household data were absent. This does not change the selected OpenSSH transport architecture or qualify its isolation or deployment integration. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json).

Manual ARM64 Compose preflight [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) confirmed the native macOS ARM64 host but stopped because no Docker CLI was available on the selected runner. It did not reach the daemon, Compose, image build, or App Server; this is **BLOCKED** runner availability evidence, not an isolation result. The selected OpenSSH transport remains the architecture decision while product integration and both deployment qualifications remain pending. See the [sanitized ARM64 artifact](../../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json).

A separate local ARM64 launch recovery check found the existing OrbStack app bundle incomplete. The exact cask-checksummed DMG matched its published hash, but macOS code-signature verification failed and LaunchServices did not open it. No signature bypass or privileged link change was attempted; this adds no transport or isolation evidence and does not qualify standalone ARM64. See the [sanitized local artifact](../../spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

The current-head host-only x64 diagnostic [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) showed direct and outer Bubblewrap success but `EPERM` for host and inner user-namespace probes and `user_namespace_permission_denied` for all seven nested variants. The runner reports `apparmor_restrict_unprivileged_userns=1`; Ubuntu's [security documentation](https://documentation.ubuntu.com/security/security-features/privilege-restriction/apparmor/) describes AppArmor policies that deny unprivileged user-namespace creation unless a profile permits it. The observation is consistent with that mechanism, but unreadable host profiles and the lack of an exact policy snapshot mean causation is not established. No Codex or provider activity occurred. This reinforces the need to qualify the Worker on a host where the selected child boundary works without weakening host policy; it does not change the transport decision or pass child isolation. See the [sanitized artifact](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).

The latest approved native x64 alpha child run [52716195327](https://github.com/vypdev/habitat/actions/runs/52716195327) completed initialize/initialized and ephemeral `thread/start`, then failed built-in `command/exec` at `namespace_setup`. MCP status was failed with zero tools and no child or grandchild report. It used synthetic markers only, no provider authentication, model catalog, turn, or HA; runner process egress was not isolated. This does not change the selected OpenSSH transport architecture or qualify its isolation or deployment integration. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, HAOS remains **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52716195327.json).

Manual diagnostic [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) repeated on native Linux x64: direct and outer Bubblewrap passed; host and nested user namespaces failed with `EPERM` / `user_namespace_permission_denied` across all seven variants. The sampled host reported `apparmor_restrict_unprivileged_userns=1` and the outer child category `unpriv_bwrap`, but active host profiles were unavailable. This is consistent with a user-namespace restriction and does not establish AppArmor causality or a Codex child result. No runtime child or provider activity occurred. The transport decision is unchanged; child isolation remains **FAIL** and both deployment qualifications remain open. See the [sanitized artifact](../../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json).

The approved alpha child attempt [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) reached ephemeral `thread/start` but built-in `command/exec` failed with sanitized `namespace_setup`; MCP status was failed with zero tools and no child or grandchild report. It used no provider authentication, model catalog, turn, HA, or household data. This does not change the selected OpenSSH transport architecture or qualify child isolation/product integration. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json).

Manual host preflight [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) found no usable QEMU/KVM path on the sampled x64 runner: the CPU virtualization extension and `/dev/kvm` were present, but the runner account lacked device access and QEMU/libvirt tools were absent. It also found no container CLI. No policy changed and no VM ran. A dedicated VM remains a possible qualification topology only after a host with usable virtualization is provisioned; this result does not qualify the Worker. See the [sanitized artifact](../../spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json).

The one-shot alpha child probe [52746844007](https://github.com/vypdev/habitat/actions/runs/52746844007) again completed initialization and ephemeral `thread/start`, then failed built-in `command/exec` at `namespace_setup`. MCP returned failed with zero tools and no child or grandchild report. The synthetic suite passed 292/293 tests with one macOS-only skip; no provider auth, model catalog, turn, tool callback, or HA was used. This does not change the selected OpenSSH transport architecture or qualify the Worker. Stable `0.180.0` remains pinned; native x64 child isolation and R-SEC-02 remain **FAIL**, HAOS and standalone Compose remain **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52746844007.json).

The latest approved alpha child run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) repeats the x64 `namespace_setup` failure after initialization and ephemeral thread startup; MCP returned zero tools and produced no child or grandchild report. Both jobs reported `ubuntu-runner-2`, but no host fingerprint was collected, so the suite's user-namespace preflight does not establish the runtime failure's cause. No provider auth, model catalog, turn, callback, or HA was used. The result does not change the OpenSSH decision or qualify the Worker. Stable `0.180.0` remains pinned; R-SEC-02 and native x64 child isolation remain **FAIL**, HAOS and standalone Compose remain **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).
