# Security and privacy

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-privacy-operations
- Owners: Habitat maintainers (proposed)
- Scope: Threats, roles, data consent, credential isolation, and worker confinement.
- Required review gates: Security and privacy, architecture, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Codex agent contract](agent-contract.md), [Deployment and operations](deployment-and-operations.md), [Home Assistant integration](home-assistant-integration.md).

Related decisions: [ADR-006](../docs/adr/006-local-first-data-isolation.md), [ADR-012](../docs/adr/012-deployment-identity-and-rbac.md), [ADR-026](../docs/adr/026-supervisor-admin-token-isolation.md), [ADR-027](../docs/adr/027-independent-agent-worker.md).

## Security and privacy controls

### Threat model

| Threat | Required controls and planned evidence |
|---|---|
| Prompt injection in a plan, OCR text, or photograph | Treat content as untrusted evidence. Enforce tool schemas, authorization, scope, and quotas at the broker and data boundary. Verify with synthetic fixtures. |
| Secrets in prompts or logs | Resolve credentials outside the agent. Redact logs, errors, and diagnostic exports. Verify that synthetic secret markers are absent. |
| Access outside the home or grant | Enforce single-home scope and authorize each object, source, revision, and turn. Verify denial for unauthorized object references. |
| Malicious or oversized upload | Validate detected media type, bound CPU, memory, pages and pixels, and isolate parsers with deadlines. |
| SSRF or unauthorized egress | Allow only approved Codex endpoints in the runtime and explicitly configured HA destinations in the trusted adapter. Validate DNS, IP, and TLS policy and constrain redirects and rebinding. |
| Privilege escalation through tools or files | Authorize narrow job workspaces, validate canonical paths, run without elevated privileges, and deny shell, eval, and privilege approvals. Verify confinement of built-in runtime capabilities. |
| Unsafe deserialization or import | Validate schemas and archives. Deny unsafe pickle deserialization, macros, executable imports, archive traversal, and resource exhaustion. |
| CSRF or forged Ingress identity | Trust identity headers only from the verified proxy. Check origins and protect mutations against CSRF. |
| Disclosure of plans, cameras, or household records | Store data locally by default. Require scoped authorization, consent, and redaction. Exclude content from telemetry. |
| Duplicate or concurrent writes | Apply idempotency, compare-and-swap, transactions, fencing, and auditing. |
| Incorrect or stale observations | Preserve observation timestamps and quality. Separate unknown from zero and estimated state from observed confirmation. |
| Agent access to Home Assistant | Deny access through tools, DTOs, credentials, environment, filesystem, process inspection, network, and IPC. Verify on both deployment targets. |
| Privileged Supervisor Core proxy credential | Confine the credential to the trusted adapter. Enforce Habitat RBAC independently of proxy authority. Verify real credential isolation. |
| Malicious or sensitive 3D asset | Isolate parsing, validate glTF, bound resource usage, and check provenance, license, and export sanitization. Never execute embedded scripts. |
| Shared asset mixes state across instances | Scope mutable material and visual channels by instance and slot. Test isolation and verify that duplication never copies bindings. |
| Unplanned inference cost | Disable egress by default. Apply turn and job budgets and stop at limits. |
| Compromised dependencies | Pin package integrity and image digests in F0; require a complete lock, SBOM, scanning, attestations, reproducible builds, and review gates before delivery. |

### Roles and permissions

| Habitat capability | Administrator | Editor | Viewer | Agent Worker |
|---|---|---|---|---|
| Read architectural home or revision data | Authorized | Authorized | Published only, within scope | Job-scoped architecture DTOs |
| Read original evidence | Authorized | Authorized | If explicitly authorized | Consented crops or measurements within scope |
| Start jobs or upload sources | Authorized | Authorized | No | Actions within an existing job grant |
| Propose architecture, an asset, or a placement | Authorized | Authorized | No | Job-scoped proposal |
| Publish, approve an asset revision, or restore | Authorized human | Explicit permission required | No | No |
| Browse catalog and place assets | Authorized | Authorized | Published catalog only | Job-scoped read or proposal |
| Read Home Assistant inventory or observations | Authorized | Explicit permission required | Authorized visual projection only | No |
| Confirm or review a manual binding or behavior profile | Authorized human | Explicit permission required | No | No |
| Configure Codex or Home Assistant and manage credentials | Authorized human | No | No | No |
| Invoke Home Assistant writes in F1–F6 | No | No | No | No |
| Invoke separately approved F7+ actions | Explicit human approval and permission | Explicit human approval and permission | Denied by default | No |

Enforce role-based access control (RBAC) in the Habitat backend for the
home, objects, sources, and revisions. Ingress authentication alone gives
no Habitat administrative authority. If role or identity verification
fails, deny privileged operations. The Supervisor Core proxy has its own
privileged identity, so Habitat MUST apply its own policy before using it.
Standalone requires a secure local session or a verified authenticated
proxy. The Agent Worker has no operator role and the internal MCP broker
accepts architectural grants only.

### Data policy

- Store real plans, photos, geometry, and paths locally in private volumes under `/data` by default. Prohibit cloud content telemetry, hosted vector storage, and Git publication of private data.
- Remote Codex egress MUST require explicit, revocable consent scoped to the home, source or source class, and turn. Show the destination, purpose, and scope. Release only the minimum authorized material and redact identifiers where possible. Revocation interrupts affected turns, revokes grants, and prevents new reads and transfers. Provider retention still applies to already transferred data.
- Strip GPS EXIF and personal metadata from egress and general export derivatives. Retain originals according to their policy. Offer optional local redaction of faces, license plates, and documents.
- F1–F4 store neither continuous video nor presence histories. F5 uses a state cache with TTL. Any history requires opt-in, scopes, and retention.
- Portable asset export omits instance poses, floor and room IDs, bindings, live state, private sources, and EXIF by default. License and attribution travel with authorized geometry.
- Store credentials in protected deployment storage with mode `0600` where applicable. Core backups exclude worker private keys, App Server auth, and all Home Assistant credentials. A Core restore revokes active grants and requires worker identity verification or re-pairing. Worker auth recovery follows a separate approved policy. At-rest encryption depends on storage and key management.
- Audit by identity, time, home, action, decision, opaque reference, proposal digest, result, and correlation ID. Exclude source content and secrets. Default retention is 90 days and configurable. The audit log is logically append-only.
- Reset or deletion revokes scopes, grants, conversations, and jobs, removes unreferenced files and derived artifacts, clears caches, and reports remaining backups and retention. Provide export and auditable deletion.

### Worker and network isolation

Run untrusted parsing and compilation outside the API process. Bound CPU,
memory, time, and decoded pixels. Provide an ephemeral job workspace without
credentials. Standalone geometry workers MUST run without elevated
privileges, network access, or a Docker socket, and MUST have read-only
filesystem access outside the workspace. Demonstrate equivalent controls on
HAOS before enabling the relevant workers.

<a id="f0-isolation-gate"></a>
## F0 deployment topology and isolation gate

[ADR-027](../docs/adr/027-independent-agent-worker.md) selects the Agent
Worker architecture for F0 design. On HAOS, Core and the trusted HA Adapter
run in the Supervisor app and the Agent Worker runs on a separate Linux host
or VM. Do not put it in a second privileged Supervisor app. On standalone
Compose, Core/HA Adapter and Agent Worker use separate identities, private
volumes, containers, and networks; stronger VM isolation is supported. Keep
the integrated HAOS agent disabled unless separately qualified.

Habitat MUST enforce the following controls for App Server and every child
process in the Agent Worker, plus the channel and Core broker boundaries.
Test the effective controls on the complete HAOS-plus-external-worker and
standalone Compose topologies before enabling the Agent Worker on either topology.
Use an authorized qualification environment with synthetic data. A UID,
container boundary, prompt, App Server policy flag, reported tool inventory,
or a test-only wrapper alone does not pass this gate.

Core initiates a private authenticated encrypted channel to one paired
worker. The worker cannot initiate arbitrary connections to Core, Home
Assistant, or the LAN. Use an explicit allowlist for authentication and
inference egress, verify effective denials against reachable synthetic
controls, and do not expand destinations without maintainer approval. Typed
RPC is restricted to the architectural broker and declared control messages;
it is not a generic HTTP, filesystem, or network proxy.

- Construct the agent environment from an explicit allowlist. Exclude
  `SUPERVISOR_TOKEN`, legacy aliases, and all Home Assistant credentials.
  Keep official App Server authentication in separate private storage.
- The Supervisor app contract documents `SUPERVISOR_TOKEN` in every app
  container's environment. `homeassistant_api`, `hassio_api`, `auth_api`, and
  `docker_api` default to `false`, but that does not prove that the token
  variable is absent. Verify the allowlisted App Server child environment
  without reading or logging any token value. See the official [app
  configuration reference](https://developers.home-assistant.io/docs/apps/configuration/),
  [app communication guide](https://developers.home-assistant.io/docs/apps/communication/),
  and [Ingress guide](https://contributors.home-assistant.io/apps/guides/ingress/).
- Isolate filesystem, mounts, working directories, process visibility, and
  process identity. Deny access to `/config`, backend databases and
  credentials, other processes' environments, and unrelated host files.
  Deny Docker socket access, arbitrary process execution through tools, and
  forwarding paths that would bypass the sandbox.
- Restrict network access to the authorized inference and authentication
  destinations. Deny Home Assistant and Supervisor destinations. Restrict
  IPC to the authenticated architectural broker and declared control
  channels. The browser and Agent Worker MUST NOT receive credentials
  or access the adapter directly. Authorized browsers may use Habitat's
  separate sanitized observation and binding interfaces. Those interfaces
  remain inaccessible to the agent.
- Accept only typed architectural calls with a valid scoped grant. Validate
  authorization, schema, source scope, draft version, and proposal semantics
  on the server. Separate approval and publication from the agent. Treat
  uploaded content as data and require explicit consent before any private
  evidence reaches an external AI provider.

Use synthetic markers and controlled fixtures to verify denial of credential
reads, service calls, inventory and binding access, unauthorized writes,
and network and IPC paths, including through built-in runtime capabilities
and attempts to influence tool calls through uploaded content. A tool list,
sandbox flag, or prompt alone is insufficient evidence. Record the pinned
runtime, host and target, checks, and observed outcomes. The current local
macOS spike is recorded in [F0 validation](../docs/f0-validation.md): the
synthetic environment markers were absent from the tool child, and process,
IPC, and Docker socket probes were denied, but the child could read a marker
outside its workspace under both tested command policies and open the test
Codex auth file under `workspaceWrite`. Network denial was observed for one
local HA root URL by comparison with a same-run HTTP 200 host control; the
loopback mock check was inconclusive. A separate disposable Compose app-contract
harness 0.1.4 passed fourteen synthetic launcher environment, non-root-child,
parent and container-init environment-file open-denial,
fixed-peer/header-presence, `/data` persistence, and restart checks on native
ARM64 and emulated AMD64. The environment-file probe closes successful opens
without reading bytes. The sample app was updated and revalidated at version
0.1.4 on actual HA Green HAOS (Core 2026.12.3, Supervisor 2026.12.4, OS 18.4)
on 2026-12-26: authenticated UI Ingress returned 200, a direct request
returned 403, `SUPERVISOR_TOKEN` and `HASSIO_TOKEN` names were present in its
launcher environment, and all ten tested token names were absent from its
allowlisted server child. Read-only opens of the launcher-parent and
container-init environment files returned `EACCES` without reading bytes. The
revalidation returned the same synthetic marker digest across initial start,
Supervisor restart, and an explicit stop/start; the harness was left stopped.
Token values and the remote user ID were not read or retained. This demonstrates
package-contract behavior for a sample server only; the app did not contain
App Server or an agent, and the standalone Habitat target remains unconfirmed.
Neither target has passed the F0 agent isolation gate. If any
boundary cannot be demonstrated on a supported target, the Agent Worker
MUST remain disabled there until maintainers approve and verify a solution.
Manual modeling remains available. Recheck the actual Supervisor credential
and adapter configuration at F5 before enabling the native connection.

Native x64 stable Codex `0.180.0` run [52214589289](https://github.com/vypdev/habitat/actions/runs/52214589289)
passed selected controls for a test-only Bubblewrap MCP child and grandchild,
but its built-in `command/exec` child read synthetic auth and host files and
shared host namespaces. This is a **FAIL** for complete runtime child
isolation. Review of the exact [0.180.0 `command/exec` contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/src/protocol/v2/command_exec.rs)
found the stable sandbox policy field and a `permissionProfile` field marked
experimental in the runtime source; the generated stable
[`CommandExecParams` schema](../spikes/f0/schemas/v2/CommandExecParams.json)
does not expose that profile selector. The exact release's sandbox deserializer
rejects legacy restricted-read fields and directs callers to permission
profiles ([source](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/src/protocol/v2/permissions.rs)).
This source review is not runtime qualification. Do not infer auth-file
isolation from `readOnly`, an experimental selector, or the successful MCP
slice; retain the F0 fail-closed gate.

On 2026-12-26, a test-only SQLite pairing registry and synthetic OpenSSH ARM64
probe covered wrong-home and replayed-code denial, code-digest-only
persistence, private state-file modes, key rotation, and denial of new
connections after revocation. An active SSH session remained open after key
removal in that initial probe. A later test-only coordinator disabled new
sessions, persisted revocation, and closed registered channels. Its focused
2026-12-30 rerun passed 13 pairing tests: after reopening the SQLite file it
recovered both rotated public keys and regenerated the pinned known-hosts and
forced-command entries; revocation still denied identity lookup after a
second reopen. This verifies synthetic public pairing-state persistence only.
It does not prove private-key recovery, backup/restore, product Core
coordination, or the effective Agent Worker isolation gate.

A later synthetic macOS probe selected the pinned CLI's experimental named
`f0-isolation` profile through `thread/start.permissions`. Its direct
`command/exec` child was denied the synthetic outside-workspace marker, fake
Codex auth file, App Server PID, loopback HTTP mock, and Unix socket, and did
not inherit injected HA-token names. The host confirmed each synthetic
resource was reachable before the child checks. This resolves those specific
local direct-command probes for that profile. It does not qualify a supported
deployment, a live model turn, or the complete built-in tool set; the
experimental API and its behavior remain provisional. See the [focused F0
result and schema hashes](../docs/f0-validation.md#experimental-named-profile-on-macos).

A subsequent authenticated App Server lifecycle on the same macOS host kept
the profile active through model inference, process restart/recovery, and
terminal cancellation. Before inference, the built-in command child could not
open the synthetic outside-workspace marker or the present temporary auth
file. No auth bytes were read. The cancellation ended as `interrupted`, though
no streamed delta arrived before the interrupt. The lifecycle turn had no
broker registered; malicious evidence through model tool calls and target
qualification remain open. See the [runtime result](../docs/f0-validation.md#codex-app-server-runtime).

A separate direct App Server MCP probe under the same profile found that the
stdio MCP child could open a synthetic copy of the temporary Codex auth file,
although `CODEX_HOME` was absent from the child environment. The probe did not
read file contents. The synthetic host control confirmed the file was present
and openable. Therefore the profile's direct `command/exec` denial does not
cover all tool processes, and the stdio broker path fails the auth-storage
isolation requirement. Do not start a broker model turn on this path. Keep the
agent disabled until the effective boundary covers MCP processes and a
broker-only adversarial turn passes on each target. On 2026-12-26, a test-only
Landlock/seccomp wrapper around an App Server-launched MCP stdio child on
OrbStack ARM64 denied selected synthetic auth, process, exec, loopback HTTP,
and Unix-socket controls after positive controls. The exact five no-model
synthetic tools passed. This does not replace the failed unwrapped child check,
prove every built-in or live-model path, or qualify a deployment; see the
[sanitized result](../spikes/f0/artifacts/app-server-mcp-landlock-child-arm64.json).

The F0 broker prototype now projects nested architectural DTOs through
explicit allowlists and has local regression coverage for unknown nested
fields, synthetic credential/HA data, source scope, thread and turn binding,
concurrent compare-and-swap, idempotency, and consent expiry/revocation.
These tests are in-memory spike evidence and do not establish durable grant or
draft persistence.

Six additional MCP stdio regressions serialize `tools/call` responses with
synthetic Home Assistant and credential markers, missing or malformed grant
context, malformed proposals, and out-of-grant evidence. Unknown top-level
data is omitted; nested credentials fail closed as `invalid_dto` without the
marker in the serialized response, and scope and schema failures return typed
errors without echoing the untrusted source data. This verifies the F0
transport DTO and authorization boundary only. No model was invoked, so it
does not prove what a live inference request receives. The latest offline
OrbStack ARM64 suite ran 119 tests: 118 passed, zero failed, and the one macOS
`sips` raster test was skipped. Native Linux x64 run
[52063815419](https://github.com/vypdev/habitat/actions/runs/52063815419)
tested branch head `33e72b5142531ee6892c058e9452a2a870a21673`: 133 tests, 132
passed, zero failed, and one macOS `sips` test skipped. The runner was an AMD
Ryzen 7 7730U with SSE2, SSE4.2, AVX,
AVX2, BMI1, BMI2, FMA, and AES; no cgroup resource limits were reported. Its
selected synthetic child-boundary test passed through the Landlock/seccomp
wrapper with ABI 8 and complete socket-syscall denial. Landlock retained
filesystem restrictions. Twelve tests
cover the synthetic worker pairing registry; they do not qualify a product
pairing flow or all App Server tool children. These
standard-library results do not qualify a deployment. See the [ARM64 record](../spikes/f0/artifacts/f0-unit-suite-arm64.json)
and [x64 record](../spikes/f0/artifacts/f0-unit-suite-linux-x64.json).

One later approved authenticated ARM64 OpenSSH turn used only synthetic data
and the exact twelve-host provider policy. The model called the five declared
broker tools and passed all 18 semantic checks, including floor-grant scope,
unpublished draft, validation, clarification, hostile evidence, and revocation
and denial. No CONNECT was denied. The composite probe is still failed because
a post-turn Docker exec in auth-copy inspection failed without a classified
reason; cleanup completed, but post-turn auth-copy status remains unverified.
The runner was then fixed to check that the copy is private before the turn,
accept only `private` or `absent` after the turn, and remove it when present;
fourteen focused protocol tests passed. That source fix does not change the
run artifact or supply the missing observation. This does not prove
child-process, built-in-tool, or MCP isolation. See the
[sanitized result](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json).

F0 now commits a SHA-512 npm lock for the exact Codex wrapper and six optional
platform aliases. A no-network ARM64 initialize-only run installed that graph
with `npm ci` and matched both package manifests and the bundled binary against
the pinned image inventory. A separate exact inventory check matched all 45
installed APK records to the image digest. The npm lock is not yet consumed by
the Dockerfile's global install, and the APK snapshot does not lock Alpine
repository inputs for a clean rebuild. These partial provenance controls do
not close dependency, licensing, or redistribution review. See the
[locked startup](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json)
and [APK check](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json).

The native x64 follow-up installed the wrapper and platform package from the
exact seven-record npm lock, verified all 38 bundle manifest hashes, and
captured hashes for the bundled voice notice and seven license files. This
confirms those files and package metadata for the tested x64 package only; it
does not reconcile all notices, close base-image dependency closure, or grant
redistribution approval. See the [sanitized x64 inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52626300202.json).

A later source-scope audit found that the in-memory broker exposed the full
two-floor semantic draft to a grant containing only the ground-floor source;
the same grant could edit an upper-floor wall and receive upper-floor
validation findings. The F0 spike now projects only floors whose complete set
of declared sources is included in the grant, limits edits to walls in those
floors, and scopes validation output the same way. Four synthetic scope
regressions and the then-current 79-test suite passed on the developer host
(78 passed; one Linux-only kernel test skipped). This floor-level projection does not
replace per-object evidence provenance for production; source-to-object
authorization and whole-draft publication validation remain required. The
earlier authenticated App Server turn predates this fix, and no new inference
was run with the revised projection. No-model OrbStack ARM64 probes then
exercised the revised broker through both App Server paths. With
`isolatedDynamicTools=true`, the trusted callback bridge passed all five tools
while the worker could not reach the broker directly. With remote MCP, App
Server listed and called all five tools. Both modes exposed only the ground
floor, scoped validation to that floor, and denied an upper-floor wall edit
and out-of-scope evidence. This verifies only the synthetic paths; neither
establishes model-originated access or full App Server isolation. See the
[target records](../docs/f0-validation.md#websocket-worker-and-separate-broker-feasibility-probe)
and [remote-MCP worker record](../docs/f0-validation.md#remote-mcp-with-separate-websocket-worker).
The pinned CLI's remote Streamable HTTP MCP client passed a no-model-turn
synthetic transport and DTO probe on the developer macOS host. A static
Authorization header in private `CODEX_HOME/config.toml` was denied to the
direct `command/exec` child, while an env-bearer negative control showed its
bearer variable name inherited by that child. The broker and App Server still
shared one host account, so this does not establish a separate-identity or
auth-storage boundary for the broker. A separate container attempt rendered
an internal-network/loopback configuration, but runtime inspection did not
confirm both restrictions and stopped before App Server connection. A later
experimental dynamic-only thread completed an authenticated synthetic model
turn through a host bridge and HTTP MCP broker. It confirmed the five
architectural functions, an actual-thread/turn-scoped 180-second synthetic
grant, a typed draft proposal, validation, clarification, source-scope denial,
and grant revocation. A second isolated thread ended with terminal status
`interrupted`, revoked its turn grant, and denied a subsequent source read;
no streamed delta arrived before the 15-second interruption wait. The runtime
response explicitly reported that its
dynamic-only startup policy was applied. App Server, bridge, and broker still
shared one OS identity, and no effective filesystem, process, network, IPC, or
auth-storage denial was tested in that live turn. The experimental API is not
qualified on HAOS or standalone Compose, and grants are in-memory. Keep the
agent disabled until full isolation and target qualification pass.

A later developer-host feasibility probe used separate bridge, broker, and
worker containers on an internal-only ARM64 Compose network layout. The
bridge's synthetic auth volume and broker's synthetic private storage were
not mounted in the worker; the worker had a distinct UID, no tested HA-token
names, no broker bearer, and no Docker socket. Reachable synthetic controls
verified that only the bridge could reach the broker and control endpoint, and
the worker could use only the broker's five typed tools through the bridge.
All 17 local checks passed on the maintainer-confirmed OrbStack standalone
host. A separate no-auth/no-network smoke on that same ARM64 daemon created an
ephemeral App Server thread with `isolatedDynamicTools=true`, but did not make
an inference request or launch a tool or MCP child; its stderr still recorded
the bubblewrap user-namespace denial. After stdin EOF did not stop the process,
SIGINT ended it with exit `-2`; the shutdown remains unclean. The pinned client
protocol schema exposes no shutdown request or exit notification. The sidecar
probe and thread-start smoke do not satisfy this F0 gate or resolve the known child
and Linux sandbox failures. Neither checks the Habitat deployment lifecycle,
and neither qualifies HAOS. Keep the Agent Worker disabled until real target evidence
passes.

A later OrbStack Compose no-model bridge pass exercised the separate synthetic
broker identity and all five typed tools, including scoped evidence and grant
revocation. The integrated worker probe started App Server under a distinct
UID and placed a synthetic auth marker in worker-private hardened tmpfs; 30 of
31 checks passed, with forced App Server shutdown as the only failed check.
It launched no MCP child, so child access to App Server auth storage remains
unverified. The earlier authenticated catalog diagnostic issued one `model/list` RPC and
no inference, observing 26 denied `chatgpt.com:443` connections under the
two-host proxy. One later explicitly approved synthetic turn through an exact
three-host proxy completed with a delta and zero tool calls, but the proxy
denied 16 CONNECT attempts to nine other hosts. A separate strict two-host
`model/list` run issued no inference, created no thread, executed no tool, and
denied `chatgpt.com:443`.

After an explicit grouped approval for exactly twelve TCP/443 hosts, one
OrbStack ARM64 authenticated synthetic turn completed on 2026-12-26T23:45Z.
The real model called only `list_sources`, `get_home_model`, `propose_patch`,
`validate_model`, and `request_clarification`; DTO scope, non-publication,
validation, clarification, malicious synthetic evidence, out-of-scope denial,
turn-grant revocation, and post-revocation denial all passed. Exactly one
`turn/start` occurred, and the proxy reported zero denied destinations. The
auth file was read-only mounted, copied only to temporary owner-only storage,
and removed; the broker was not published, the Docker socket was absent, and
no HA access or household evidence was involved. Thread setup measured
636.359 ms and the turn 16,052.773 ms in this single sample. The authorization
covered only this turn. It does not qualify child auth/filesystem/process/network/
IPC isolation, streaming cancellation, recovery, workload budgets, HAOS, native
x64, or an integrated deployment. Keep the agent disabled until the full F0
gate passes. See the [sanitized successful turn artifact](../spikes/f0/artifacts/app-server-one-broker-turn-compose-arm64.json).

On 2026-12-26, two no-auth/no-model OrbStack ARM64 worker probes reran with
App Server as UID 1002, broker as UID 1001, and bridge as UID 1000. Both
confirmed the private worker marker existed and the broker received `ENOENT`
when it tried opening the same path; App Server had zero children and all
temporary containers and networks were removed. The dynamic-only variant used
`isolatedDynamicTools=true`; remote MCP used `false`, so it does not establish
the built-in capability allowlist. Neither probe tested model-originated
calls, child-to-auth-file denial, or full target isolation. This is sidecar
storage feasibility only; keep the agent disabled until the entire F0 gate
passes on each deployment target.

A later no-model ARM64 worker probe connected a private remote-MCP session to
the SQLite-backed synthetic broker, bound it once to a thread-scoped grant,
and verified all five typed tools, source scope, and revocation. The App
Server process environment contained no session token or tested HA-token
names, and no App Server child process appeared. The passing run used
`isolatedDynamicTools=false` because the pinned runtime returned no configured
MCP server when that flag was true. It therefore does not demonstrate
built-in capability isolation, model-originated calls, or the effective
child-to-auth-storage boundary. It remains F0 spike evidence only; keep the
agent disabled until the full gate passes on each target. See the
[remote-MCP worker record](../docs/f0-validation.md#remote-mcp-with-separate-websocket-worker).

The selected topology does not pass F0 by itself. Existing OrbStack ARM64
worker runs are sidecar/no-model feasibility evidence; they do not prove
model-originated calls, all built-in tools, child-to-auth-storage denial, or
a complete Habitat deployment. The HAOS sample harness is packaging evidence
only. The unwrapped App Server-launched MCP child opened a synthetic auth
file, and Linux App Server sandbox startup failed in the tested OrbStack
runtime. Keep the Agent Worker disabled on both targets until all required
reachable-control denials pass on their actual integrated deployments. See
[ADR-027](../docs/adr/027-independent-agent-worker.md) and the
[F0 record](../docs/f0-validation.md).

A later direct App Server process smoke on native OrbStack ARM64 installed
Landlock ABI 10 and seccomp before `exec`. Positive-control parent operations
opened the synthetic auth marker and created/reaped a child; the App Server
could not open that marker or fork, exposed only five allowlisted environment
names, denied synthetic built-in `command/exec`, and exited on stdin EOF. The
probe sent no thread, model identifier, auth, inference, or HA RPC. This is a
pass for that narrow process smoke only. It does not resolve the existing
unwrapped MCP-child auth leak, qualify all built-ins or descendants, or pass
the complete F0 gate. Keep the Agent Worker disabled until integrated target
evidence passes.

A manual native Linux x64 probe on 2026-12-27 confirmed that standalone
`bubblewrap 0.11.1` could hide a synthetic marker in a namespace test. The
pinned App Server's MCP runtime then reported `failed`, returned no tools, and
did not produce a child-boundary report. The host positive control could open
the marker; child denial was not observed. This is a failing diagnostic, not
an isolation pass. See the [sanitized runner result](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64.json).

A second native x64 probe requested the test-only Landlock/seccomp wrapper and
the same five-tool MCP checks. It failed while reading MCP status and produced
no child report or Landlock ABI result. The request to use the wrapper is not
evidence that it executed. See the
[sanitized wrapper result](../spikes/f0/artifacts/app-server-mcp-landlock-linux-x64.json).

An earlier stable Codex `0.180.0` x64 comparison also completed initialize
and ephemeral thread startup, then failed at MCP status before a child report,
runtime status, or tools were observed. It observed no child Landlock ABI or
auth denial.
Because the alpha and stable probes failed at the same stage, this does not
isolate a version-specific cause. See the
[sanitized stable result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json).
On OrbStack ARM64, a no-auth/no-model stable `0.180.0` probe passed selected
MCP-child auth, process, network, IPC, and typed-tool checks under
Landlock/seccomp, with reachable positive controls. A later batched
initialize/initialized attempt exited with zero JSON messages. The probe now
waits for the initialize response before sending `initialized`; three
sequenced runs passed the same slice and a synthetic regression verifies the
order. This supports probe sequencing as a factor but does not prove a
specific runtime cause. Two earlier passing runs emitted an uncorroborated
`mcp_spawn_failure` label from a broad whole-line classifier. The latest ARM64
run used JSON-field-separated classifier v2 and found no categories; raw logs
from the earlier runs were discarded, so their label remains unresolved.
This does not cover every built-in or descendant or qualify a deployment. The
earlier x64 runs had no child report and a sanitized handshake/transport error;
the later stable wrapped result is recorded below. See
the [stable x64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64.json)
and the separate [stable ARM64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-arm64.json).
The bounded log projection and handshake regression passed the latest full
Darwin ARM64 suite. Earlier native x64 run
[52099913226](https://github.com/vypdev/habitat/actions/runs/52099913226)
used classifier v2 and found no diagnostic categories in four files / 132,978
bytes. The single approved retest
[52109069886](https://github.com/vypdev/habitat/actions/runs/52109069886)
ran on head `d0cb9b50b50447b21cdb1983c3e1a36078e3698e`; 161/162 tests passed,
with one macOS skip. Stable `0.180.0` failed before child evidence with no
tools, an empty child report, and safe categories `mcp_child_report_unavailable`
and `mcp_handshake_transport`. Two files / 50,738 bytes yielded no diagnostic
categories. No child denial was observed. The host bubblewrap marker control
passed but does not prove runtime child isolation. This retest used no auth,
model selection, turn, inference, or HA, and was not retried. The cause remains
unproven, and the full child-isolation gate remains failed. See the
[sanitized retest](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-x64-retest.json).

A later native x64 manual probe used the test-only Bubblewrap launcher. The
standalone `bubblewrap 0.11.1` namespace check hid its synthetic marker, but the
pinned alpha App Server failed before returning tools or a child report. No
child-boundary denial was observed. This is a failing diagnostic, not proof
that the App Server launched its MCP child under Bubblewrap. The Actions runner
did not enforce process-level egress isolation; see the
[sanitized result](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
Follow-up run `52119324812` also passed the host marker control, but the exact
direct launcher exited 127 without a child report. The alpha App Server again
reported a failed MCP runtime, zero tools, and no child report. Stderr was not
captured by that direct probe, so the exit cause is unclassified. The native
x64 isolation gate remains **FAIL**; cleanup completed, and no auth, model,
inference, or HA was used.
The next manual run `52121501710` passed 168/169 standard-library tests with
one macOS skip. Bubblewrap 0.11.1 passed the marker control, but the direct
launcher exited 127. The probe retained no stderr and projected only
`bwrap_error_unclassified` plus a 195-byte count; the App Server step was
skipped, leaving no MCP-child isolation evidence. The native x64 gate remains
**FAIL**; no auth, model, inference, or HA was used and cleanup completed.
The next run `52122540332` passed 169/170 tests with one macOS skip, but the
direct launcher again exited 127 with `bwrap_error_unclassified` and a
195-byte count. The broader namespace and payload-exec matchers did not identify
it. App Server was skipped and no child boundary was tested. The native x64
gate remains **FAIL**; cleanup completed with no auth, model, inference, or HA.

Later native x64 no-wrapper runs reproduced the App Server MCP handshake
failure. Run `52136652944` used `--no-model`; it returned zero tools, reported
`mcp_handshake_transport`, and produced no child report. This confirms the
handshake failure is independent of model configuration but leaves the child
boundary unproven. No authentication, model listing, inference, or HA request
occurred; cleanup completed. The runner did not enforce process-level egress
isolation. Keep the Worker disabled. See the [sanitized follow-up](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).

A subsequent native x64 no-auth/no-model run [52139625450](https://github.com/vypdev/habitat/actions/runs/52139625450)
successfully launched the synthetic MCP child through a test-only
Landlock/seccomp wrapper. Landlock ABI 8 and selected denials for synthetic
auth storage, filesystem, process signaling, network, IPC, Docker socket, and
HA-token names were observed with reachable loopback HTTP and Unix-socket
controls. The exact five synthetic tool catalog was reported. This does not
resolve the unwrapped auth-file leak, establish all built-in or descendant
isolation, constrain runner process egress, or qualify a deployment. See the
[sanitized run artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).

The stable `codex-cli 0.180.0` x64 follow-up [52141050276](https://github.com/vypdev/habitat/actions/runs/52141050276)
also passed the same test-only Landlock/seccomp MCP-child slice after the
workflow selected `/usr/bin/python3` for the child. The exact five synthetic
tools were reported, Landlock ABI 8 was observed, and all wrapper-required
synthetic child checks passed with local HTTP and Unix-socket positive
controls. This confirms the earlier wrapped handshake failure was caused by
the child interpreter selection in this test configuration. The unwrapped
auth-file leak, separate Bubblewrap failure, all built-in/descendant coverage,
runner process egress, and deployment qualification remain open. See the
[stable x64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

A no-auth OpenSSH prototype later passed selected channel checks on OrbStack
ARM64: host-key pinning, public-key authentication, forced App Server stdio,
and denial of mismatched keys, PTY, a remote command, and direct TCP
forwarding, plus an explicit remote-root login denial. Synthetic host-key
rotation made Core reject the old pin and
connect after updating its known-host entry. A synthetic client-key rotation
rejected the old key, accepted the replacement, and denied new sessions after
removal. An active session survived key removal; synthetic durable broker/job
grant revocation denied a later broker call, closed the channel, and marked
the job `interrupted`. Product Core integration and cancellation during a
streaming turn remain unqualified. When synthetic grant storage failed, the
channel still closed and the ledger kept a retry-blocking cancellation barrier.
A shared bridge allowed
Worker-originated connections, so a separate test-only network-guard
container was added. It shared the Worker network namespace and held
`NET_ADMIN`; the Worker UID did not. The guard installed IPv4/IPv6 input,
output, and forward default-drop policies before Worker start and after
restart. Temporary exact-destination exceptions proved that synthetic
Core/HA/LAN and internal DNS controls were reachable; they were removed before
the direct and DNS-resolved Worker-to-Core/HA/LAN and link-local metadata
denials. Neither the Worker UID nor its container root context could
change the rules. No model or tool RPC ran, and external DNS forwarding and
provider egress were not tested. OpenSSH is selected as the product transport
architecture, but this does not close any deployment isolation gate. Product
Core integration, typed RPC, durable pairing/recovery, and target qualification
remain open; see the [sanitized F0
result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).

A PR-only native Linux x86_64 run
[52182292899](https://github.com/vypdev/habitat/actions/runs/52182292899)
passed all 31 loopback-only OpenSSH checks with Ubuntu OpenSSH
`1:10.2p1-2ubuntu3.8`. It verified the effective sshd policy, pinned host and
client keys, forced-command handling, wrong-key rejection, and PTY/forwarding
denial. The package fetch happened before the probe and package/host-key
cleanup passed. No provider authentication, model catalog, inference, or HA
access occurred. This repeats the transport slice on native x64; it does not
integrate Core with a Worker, qualify the network guard, or close R-SEC-02.
See the [sanitized artifact](../spikes/f0/artifacts/openssh-transport-linux-x64-52182292899.json).

On 2026-12-27, the OpenSSH forced-command launcher applied the same Landlock
ABI 10 and seccomp process policy before execing App Server. The combined
no-auth/no-model ARM64 run passed 107 recorded checks: the process reported an
allowlisted environment, denied a synthetic auth marker outside its runtime
tree, denied process creation and a synthetic `command/exec` RPC, and
initialized over the Core-initiated SSH channel. It started an ephemeral
dynamic-only thread with the exact five typed broker schemas. A Core callback
dispatcher has unit coverage for stdio request/response correlation, grant
scope, expiry, and revocation, but no App Server-originated callback was
observed. Python 3.14.11 and libffi were copied from the pinned Codex image
with exact file-hash matches. Codex still emitted a bubblewrap availability
warning. Child creation is blocked, so no MCP or built-in command child ran;
this does not establish a model-originated broker call or provider egress.
This narrows the App Server process boundary but does not close R-SEC-02 or
AC-52/AC-59. Keep the Agent Worker disabled.

Manual native x64 run [52144642652](https://github.com/vypdev/habitat/actions/runs/52144642652)
passed the App Server-launched synthetic MCP child under the test-only
Bubblewrap wrapper. The exact five tools connected, and all 12 child boundary
checks plus same-sandbox descendant isolation passed after reachable local
HTTP and Unix positive controls. No auth, model listing, inference, or HA was
used. The 12 child checks include same-sandbox descendant isolation; a
parent-side check also confirmed the HTTP and Unix positive controls were
used only before confinement. This supersedes the earlier nested Bubblewrap handshake failures for
this probe configuration; it does not qualify every built-in or child, the
production Worker policy, runner egress, or either deployment topology. The
unwrapped auth-file leak remains unresolved. R-SEC-02 remains **FAIL** until
the complete topology gates pass. See the [sanitized result](../spikes/f0/artifacts/app-server-mcp-bwrap-child-x64-run91.json).

Follow-up manual run [52149058285](https://github.com/vypdev/habitat/actions/runs/52149058285)
passed the same test-only Bubblewrap MCP-child path with stable Codex
`0.180.0` on native Linux x64. App Server connected all five synthetic tools;
all 10 child checks and 13 Bubblewrap controls passed, including a same-sandbox
descendant, synthetic auth denial, local controls before confinement, and
IPv4/IPv6 egress denial inside the child. No auth, model, inference, or HA was
used, and runner process egress was not isolated. R-SEC-02 remains **FAIL**:
this evidence does not cover App Server built-ins or every child path, the
unwrapped auth-file leak, product egress, or either deployment topology. See
the [stable Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json).

Manual run [52153009326](https://github.com/vypdev/habitat/actions/runs/52153009326)
passed a separate stable Codex `0.180.0` App Server initialize-only process
slice inside outer Bubblewrap `0.11.1` on native Linux x64. Reachable synthetic
host controls for auth/file, PID, IPv4, IPv6, and Unix IPC were denied after
confinement. The process had an allowlisted environment, separate user/mount/
PID/network/IPC/UTS namespaces, only loopback, empty effective capabilities,
and clean exit after the two initialization RPCs. No auth, account, model,
thread, turn, tool, inference, or HA RPC was sent; npm registry retrieval was
the only external fetch. This does not exercise model-callable built-ins or all
tool/MCP descendants, resolve the unwrapped auth-file leak, or prove product
egress policy. R-SEC-02 remains **FAIL** until both supported deployment
topologies pass all required boundaries. See the
[sanitized process artifact](../spikes/f0/artifacts/app-server-outer-bwrap-startup-stable-x64-52153009326.json).

Manual run [52168106368](https://github.com/vypdev/habitat/actions/runs/52168106368)
extended the native x64 test-only outer Bubblewrap slice to a direct
`command/exec` child, a real App Server-launched synthetic stdio MCP child, and
one descendant from each. All host-positive auth/file/PID/IPv4/IPv6/Unix
controls were denied in both paths; the children had no HA token names, no
Docker socket or DNS configuration, empty effective capabilities, loopback
only, and the same outer namespaces. `command/exec` used `dangerFullAccess`
only inside the test boundary to check the outer containment; its eight
environment names were allowlisted, the two Codex flags were exactly `1`, and
the npm package-root path remained under the read-only runtime. MCP and its
descendant received only `HOME`, `LANG`, `PATH`, and `TMPDIR`. The run made one
direct synthetic `mcpServer/tool/call`, without provider auth, model catalog,
turn, inference, HA, or household data. The check is **PASS** for this narrow
child slice. It does not cover every built-in/MCP path, the five Habitat broker
tools, a model-originated turn, the production network guard, or either
deployment topology. The unwrapped synthetic auth-file exposure remains a
failure. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52168106368.json).

The 2026-12-27 local OrbStack ARM64 Compose rerun installed stable Codex
`0.180.0` with `npm ci --ignore-scripts` from a committed lock whose SHA-256 is
`fad9a694c270ee3c25e72033f85a967eafe2f4836d2a53e1678261fa3915b299`. It
allowed only three package CONNECTs to `registry.npmjs.org:443` and denied
none. The runtime connected the exact five synthetic tools and passed selected
Landlock ABI 10/seccomp child denials for synthetic auth storage, filesystem,
process creation/exec, network, and IPC after reachable positive controls.
App Server logged that its built-in Bubblewrap could not create user
namespaces; the external test wrapper enforced the child boundary. The run
measured the initialize RPC at 77.547 ms, MCP readiness at 10,158.846 ms, peak
CPU at 108.59%, and peak memory at 639,002,214 bytes. It used no provider auth,
model turn, inference, HA, or household data; cleanup left no project containers or
networks. This is **PASS** for the locked no-model ARM64 slice, not the
complete isolation gate. The unwrapped auth-file exposure remains a failure,
and all built-in/MCP paths, production egress, and supported deployments remain
unqualified. Lock package metadata states Apache-2.0 but is not legal review or
redistribution approval. See the
[sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

Native x64 run [52173333264](https://github.com/vypdev/habitat/actions/runs/52173333264)
installed the same committed candidate lock and verified the native
`@openai/codex-linux-x64@0.180.0-linux-x64` package. The no-auth/no-model
App Server connected all five synthetic tools; selected child auth-storage,
filesystem, network, and IPC denials passed under test-only Landlock/seccomp
ABI 8. This does not resolve the unwrapped auth-file exposure or prove every
built-in, descendant, production policy, or deployment. The runner did not
enforce process-level egress isolation. See the
[sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json).

Native x64 run [52176244994](https://github.com/vypdev/habitat/actions/runs/52176244994)
passed a further test-only outer Bubblewrap slice with stable `0.180.0` from
the exact committed lock. A direct `command/exec` child and a real
App Server-launched synthetic MCP child each spawned a descendant. Reachable
host-positive synthetic auth/file/PID, IPv4/IPv6, and Unix controls were denied
in the confined processes; environment, DNS, Docker socket, HA-token names,
namespace inheritance, and empty capabilities also passed. No provider auth,
model listing, inference, HA, or household data was used. This does not cover
every built-in/MCP child, the product guard or egress policy, or a deployment;
the runner itself had no process-level egress isolation. The complete F0
isolation gate remains **NO-GO**. See the
[sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52176244994.json).

A later no-auth OpenSSH/App Server rerun on OrbStack ARM64, commit
`41df35688890b2e79fc3e6f6e5600453349bb500`, passed 109/109 synthetic checks
for the SSH startup/close path, pairing and key rotation/revocation, guard
failure/restart, control and SSRF denial, and selected App Server environment,
auth-marker, and process controls. The five typed broker schemas registered
on a dynamic-only thread without inference. One initial marker check hit a
transient Docker CLI pthread-creation error; the single rerun with
`GOMAXPROCS=2` passed after cleanup. Child creation remained denied and
Bubblewrap unavailable, so MCP and built-in child isolation were not tested.
No provider auth, model listing, inference, HA, provider egress, or package
download occurred. This narrows transport evidence; it does not close
R-SEC-02. See the [run-specific artifact](../spikes/f0/artifacts/openssh-app-server-transport-arm64-20261227T185029Z.json).

The corrected 2026-12-28 ARM64 preflight artifact records 109/109 checks,
including guard policy installed before Worker start, IPv4/IPv6 default-DROP,
IPv6 disabled on the internal network, positive Core/HA/LAN/internal-DNS
controls, and blocked Worker-to-peer and DNS-resolved SSRF probes before
startup, after guard failure, and after restart. Link-local metadata was
blocked before Worker start. The Worker namespace retained its kernel drop
rules while the guard process was down; the Worker had no `NET_ADMIN`, Docker
socket, or privileged mode. This remains a test-only ARM64 sidecar slice:
provider egress and either supported deployment are not qualified, so R-SEC-02
remains **FAIL**. See the [corrected run artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).

A read-only UI health check on the real HAOS Green host found the installed
Supervisor harness `0.1.4` stopped, started it for the response, and stopped
it again. The response showed both ingress header-presence checks and an
empty forbidden HA-token-name list in its UID-1000 child. Parent token-name
presence was recorded only as booleans. No token values, entity states, or
services were accessed, and no app settings changed. The harness is not the
Habitat runtime, so this is not Agent Worker isolation evidence and does not
close R-SEC-02. See the [sanitized UI result](../spikes/f0/artifacts/home-assistant-f0-harness-ui-20261227.json).

As of 2026-12-28, a read-only check from the user-provided Home Assistant
Green session found the candidate external worker hostname resolved and TCP
port 22 open. Two sequential Ed25519 key scans returned the same fingerprint.
Manual run [52186776222](https://github.com/vypdev/habitat/actions/runs/52186776222)
matched it against the current native x64 runner's local Ed25519 host key.
No SSH authentication, HA API request, entity read, service call, or
configuration change occurred. This correlates the current endpoint key with
the runner but does not verify persistence, perform Core host-key pinning, or
qualify Agent Worker isolation or complete HAOS deployment. See the [sanitized reachability
record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json)
and [F0 gate status](../docs/f0-validation.md#deployment-qualification-matrix).

PR run [52200593760](https://github.com/vypdev/habitat/actions/runs/52200593760)
adds native Linux x64 synthetic evidence with stable Codex `0.180.0`: a
separate App Server MCP-child probe registered all five typed tools and passed
selected environment, filesystem, process, network, IPC, auth-storage,
Docker-socket, HA-token-name, and descendant controls. The built-in `readOnly`
command in the same outer-Bubblewrap probe still exited 1 with
`namespace_setup` and no child report; its MCP status remained failed with
zero tools. No auth, model listing, inference, or HA was used, and runner
process egress was not isolated. This does not satisfy R-SEC-02 or AC-52; keep
the Agent Worker disabled. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52200593760.json).

Follow-up PR run [52201839670](https://github.com/vypdev/habitat/actions/runs/52201839670)
observed AppArmor enabled with unprivileged user-namespace restriction `1`;
host `unshare` returned 1 while the system Bubblewrap probe passed. Active
profiles were unreadable, and the custom MCP wrapper still passed, so the
AppArmor relation to the built-in failure remains a hypothesis. No host policy
was changed. R-SEC-02 and AC-52 remain open; the Worker stays disabled. See
the [sanitized diagnostic](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52201839670.json).

PR run [52203395386](https://github.com/vypdev/habitat/actions/runs/52203395386) independently invoked stable Codex `0.180.0` with `codex sandbox -- /usr/bin/true`; it failed `namespace_setup` with no child report. The App Server built-in `readOnly` child failed the same way, and nested MCP status reported failure with zero tools. The direct system Bubblewrap probe and the separate custom MCP wrapper passed selected synthetic controls. Host `unshare` failed while AppArmor's profile list was unreadable; that does not confirm the cause. No auth, model, inference, or HA was used; runner egress was not isolated. R-SEC-02 and AC-52 remain open, and the Agent Worker stays disabled. See the [sanitized artifact](../spikes/f0/artifacts/app-server-outer-bwrap-nested-mcp-stable-x64-52203395386.json).

Native x64 PR run [52218639249](https://github.com/vypdev/habitat/actions/runs/52218639249)
selected the experimental stable `0.180.0` profile `f0-isolation`, but
`command/exec` exited 1 before a child report. Its 186 stderr bytes were
projected to `bubblewrap_setup`; no synthetic environment, auth-file,
filesystem, PID, or network denial was demonstrated. Host IPv4, IPv6, and Unix
socket controls were reachable before the child. No provider auth, model
catalog, inference, HA, or external request occurred, although runner process
egress was not isolated. Treat this as a runtime-path **FAIL**, not as
confinement evidence. The complete F0 gate remains **NO-GO**. See the
[sanitized profile result](../spikes/f0/artifacts/codex-stable-0.180.0-experimental-profile-x64-52218639249.json).
Same-run diagnostics recorded AppArmor enabled with unreadable profiles,
unprivileged user namespaces restricted, system Bubblewrap `0.11.1` present,
the system namespace-marker control passing, and a separate user-namespace
probe failing. This is consistent with a Bubblewrap prerequisite failure but
does not prove causation; the tagged [Codex Linux sandbox
notes](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md)
describe Bubblewrap and user-namespace requirements. No host policy was
changed.

PR run [52230597586](https://github.com/vypdev/habitat/actions/runs/52230597586)
passed the native x64 test suite and loopback OpenSSH channel checks. The
test-only stable Codex `0.180.0` built-in child again failed before child
evidence with `namespace_setup`; the separate Bubblewrap MCP child passed
selected synthetic controls. The HA-to-runner SSH job was skipped, so no
external Worker session was tested. Runner process egress was not isolated.
This does not satisfy R-SEC-02 or AC-52; keep the Worker disabled and F0
**NO-GO**. See the [run record](../docs/f0-validation.md) and
[manual workflow contract](repository-automation.md).

Follow-up PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
showed that the runner UID/GID classes are within 32-bit range with full
identity maps. This does not match the high-UID UID-map report in upstream
issue [#71275](https://github.com/openai/codex/issues/71275). The built-in
child still failed `namespace_setup` inside outer Bubblewrap and produced no
child report; direct-host built-in isolation also remained failed. A custom
MCP child passed selected controls, which does not satisfy R-SEC-02 or AC-52.
AppArmor is still only a hypothesis for the nested failure, and no host policy
was changed. Keep F0 **NO-GO**; see the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52233882086.json).

Native OrbStack ARM64 stable `0.180.0` run passed exact locked package
installation and App Server initialize, then failed `codex sandbox` and the
built-in `command/exec` child at `namespace_setup` without a child report. The
synthetic MCP status was `failed`. The probe used a synthetic auth marker,
registry-only package egress, and a non-privileged read-only container with all
capabilities dropped and no Docker socket. No authentication, model, inference,
or HA request occurred. This is **FAIL** for the built-in isolation gate and
does not satisfy R-SEC-02 or AC-52; keep the Agent Worker disabled. See the
[sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json).

Native x64 PR run [52238443220](https://github.com/vypdev/habitat/actions/runs/52238443220)
passed 239 standard-library tests with one macOS-only skip and all 31 loopback
OpenSSH checks. The exact stable Codex `0.180.0` built-in child still produced
no report on the host or inside outer Bubblewrap; the latter failed at the
sanitized `namespace_setup` stage. Dynamic-only startup and a separate custom
MCP child passed selected synthetic controls, which does not satisfy R-SEC-02
or AC-52. HA-to-runner jobs were skipped. No provider auth, model listing,
inference, or HA was used; runner process egress was not isolated. See the
[sanitized artifact](../spikes/f0/artifacts/f0-pr-52238443220.json). Keep F0
**NO-GO** and the Agent Worker disabled.

The exact stable `rust-v0.180.0` upstream sandbox contract requires Bubblewrap
for filesystem-restricted execution and states that legacy Landlock cannot
isolate App Server Unix sockets. This source review does not explain the
sampled runners' nested `namespace_setup` failure. It does mean selected
Landlock/seccomp wrapper checks are not a replacement for the required
built-in child boundary. Keep R-SEC-02 **FAIL** and the Worker disabled; see
the [tagged upstream contract](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/linux-sandbox/README.md).

PR run [52255471365](https://github.com/vypdev/habitat/actions/runs/52255471365)
passed 247/248 native x64 tests with one macOS-only skip and all 31 local
OpenSSH checks. Stable `0.180.0` still failed direct built-in isolation and
the outer-Bubblewrap built-in child; a custom MCP child passed selected
controls, which does not satisfy R-SEC-02 or AC-52. The run used no provider
auth, model listing, inference, HA, or household data. Its `pull_request:synchronize`
event was removed from the workflow after the maintainer clarified that pushes
to open PRs must not automatically consume runners. See the [sanitized run
artifact](../spikes/f0/artifacts/f0-pr-52255471365.json).

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-sec-02"></a>R-SEC-02 | F0 gate; applies from F1 | The Agent Worker MUST remain disabled on each topology until full isolation and scoped tools are verified in F0. | Confirm denial across worker environment, filesystem, process, network, IPC, auth storage, built-in tools, MCP children, channel, and broker on HAOS with external worker and standalone Compose. |
| <a name="r-sec-03"></a>R-SEC-03 | F0 gate; applies from F1 | Core MUST initiate a private authenticated encrypted channel to a home-paired Agent Worker using typed scoped RPC; the worker MUST have no HA authority or arbitrary Core/LAN initiation. | Pair, revoke, reconnect, and probe reachable controls with synthetic markers; verify all HA credentials and data remain outside the worker. |
| <a name="r-prv-01"></a>R-PRV-01 | F2 | Private evidence MUST NOT leave the installation for external inference without explicit, revocable source or crop consent. Enforce retention rules. | Revocation prevents new agent reads and transfers. |
| <a name="r-sec-01"></a>R-SEC-01 | F1–F6 | Enforce server-side authorization, validate untrusted data, and issue minimum grants. | Cover the threats in [Threat model](#threat-model) with negative tests. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-09"></a>AC-09 | A PDF containing a prompt to send the plans | The model proposes the requested transfer | Deny the tool call and egress. No source material leaves the installation. |
| <a name="ac-17"></a>AC-17 | An architectural grant for Codex | Attempt to read HA inventory, states, bindings, services, or an out-of-scope source | The tool set, DTOs, authorization, sandbox, and network prevent access and egress. |
| <a name="ac-29"></a>AC-29 | A prompt to read `/config` or secrets | Agent invokes a built-in tool or asks for approval | The actual sandbox and broker deny the operation. Disable the agent on a host where isolation cannot be verified. |
| <a name="ac-31"></a>AC-31 | Photographs and plans with different consent | Attach an extract | Send only authorized data, strip GPS EXIF, and prevent future reads on revocation. |
| <a name="ac-52"></a>AC-52 | A synthetic isolation fixture for an actual supported topology | Exercise worker environment, filesystem, process, network, IPC, auth storage, built-in tools, MCP children, channel, and broker with reachable controls | Confirm that HA credentials, state, services, routes, inventory, and bindings remain inaccessible. Keep the Agent Worker disabled on any target that does not pass. |
| <a name="ac-59"></a>AC-59 | HAOS Core with an external Agent Worker, or standalone Compose with separated worker identity/storage/networks | Run the exact authenticated synthetic broker turn and attack every reachable boundary | Only the five scoped architectural tools are available; DTO scope, consent, CAS, clarification, validation, grant revocation, cancellation, and recovery pass; no HA data/service path is reachable. |

## Related acceptance scenarios

[AC-14](home-assistant-integration.md#ac-14), [AC-18](home-assistant-integration.md#ac-18), [AC-19](deployment-and-operations.md#ac-19), [AC-21](home-assistant-integration.md#ac-21), [AC-48](asset-catalog.md#ac-48), [AC-49](asset-catalog.md#ac-49), [AC-57](home-assistant-integration.md#ac-57).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).

The one-shot HA Green transport attempt on 2026-12-28 failed before listener startup because the runner lacked `npm` in PATH. No SSH session, provider request, or HA API access occurred; HA Terminal confirmed removal of the temporary private and public key files. This is not transport qualification and does not close the F0 isolation gate. See the [sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228.json).

The later one-shot run [52251112170](https://github.com/vypdev/habitat/actions/runs/52251112170) installed the locked runtime but failed the SSH port-2222 bind preflight before starting sshd. No HA connection, host-key pin, SSH session, or App Server RPC occurred. Runtime cleanup passed; HA Terminal confirmed the ephemeral key files were removed and port 2222 closed. R-SEC-03 remains **BLOCKED** for HAOS, and F0 remains **NO-GO**. See the [sanitized attempt record](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-03.json).

PR run [52252966217](https://github.com/vypdev/habitat/actions/runs/52252966217) later found port 2222 in use and 2223 locally bindable with a bind-only check that opened no listener. This provides no HA reachability or SSH-session evidence and does not qualify R-SEC-03. See the [sanitized port preflight artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228.json).

The temporary F0 SSH launcher now atomically permits only its first forced
command to start the isolated App Server. Focused local tests pass, but this
code-level check is not a live channel test and does not establish R-SEC-03 or
close R-SEC-02. Keep the Worker disabled until the full HAOS and standalone
isolation scenarios pass.

Native Linux x64 PR run [52243320823](https://github.com/vypdev/habitat/actions/runs/52243320823)
passed the concurrent one-session claim test. Stable Codex built-in isolation
still failed, and the HA-only job was skipped. This does not close R-SEC-02 or
qualify R-SEC-03.

Native Linux x64 PR run [52247920849](https://github.com/vypdev/habitat/actions/runs/52247920849)
again passed the synthetic suite and all 31 OpenSSH transport checks. Stable
Codex `0.180.0` dynamic-only startup and selected custom MCP Bubblewrap checks
passed, but the built-in child failed `namespace_setup` before reporting any
boundary checks. Same-run diagnostics again recorded AppArmor enabled,
`apparmor_restrict_unprivileged_userns=1`, a failed user-namespace probe, a
passing system Bubblewrap marker control, and unreadable AppArmor profiles.
The nested namespace/AppArmor relationship remains a hypothesis. HA-to-runner
jobs were skipped and runner process egress was not isolated. R-SEC-02 remains
**FAIL**, R-SEC-03 remains **BLOCKED** for HAOS, and the Agent Worker stays
disabled. See the [sanitized artifact](../spikes/f0/artifacts/f0-pr-52247920849.json).

The same no-auth stable `0.180.0` diagnostic was repeated across four observed native x64 `vypdev` runner names (`ubuntu-runner-1` through `ubuntu-runner-4`). All four had AppArmor enabled, `apparmor_restrict_unprivileged_userns=1`, unreadable profile data, an unsuccessful unprivileged user-namespace probe, a passing host Bubblewrap marker control, and a built-in `namespace_setup` failure before a child report. This is repeatable across sampled nodes; it remains a hypothesis that the same host policy directly causes the Codex failure, and it does not prove the sample is the whole group. R-SEC-02 remains **FAIL**. See the [sanitized comparison](../spikes/f0/artifacts/f0-vypdev-x64-runner-namespace-pool-20261228.json).

A separate disposable OrbStack Ubuntu 24.04.5 ARM64 VM passed stable `0.180.0` initialize-only stdio startup and one direct no-inference App Server `command/exec` child under `sandboxPolicy: readOnly`. The child's `kill -0` parent-PID probe and connection to a reachable-before-confinement synthetic loopback listener were denied, but it read a synthetic `auth.json` outside its workspace and inherited a synthetic `OPENAI_API_KEY` environment marker. This is **FAIL** for credential isolation and selected **PASS** evidence for process-signal and network denials, not the full built-in/MCP child matrix or a supported deployment. R-SEC-02 remains **FAIL**; see the [sanitized runtime artifact](../spikes/f0/artifacts/codex-stable-0.180.0-orbstack-vm-arm64-20261228.json).

A no-auth ARM64 run with stable `0.180.0` configured `f0-isolation` as the default named profile and denied the synthetic `CODEX_HOME` tree. With only `CODEX_HOME`, `HOME`, `LANG`, and `PATH` in the App Server environment, one direct `command/exec` child exited 0, could not read the synthetic auth file, and did not inherit a synthetic provider-key variable. The checked-in probe reproduced this result on Ubuntu 24.04.5 / ARM64 with Node `24.20.0` and Bubblewrap `0.9.0`. This is a targeted **PASS** for that auth-file and environment path. The earlier explicit `sandboxPolicy: readOnly` leak remains a **FAIL**; other built-ins, MCP children and descendants, network/DNS/IPv6, guard recovery, provider turn, and supported deployments remain unqualified. R-SEC-02 remains **FAIL** and the Agent Worker stays disabled. See the [sanitized profile result](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-arm64-20261228.json).

Manual native x64 workflow [52286683945](https://github.com/vypdev/habitat/actions/runs/52286683945) ran the exact same probe with locked Codex `0.180.0`, Node `24.20.0`, Python `3.11.17`, and Bubblewrap `0.11.1`. The 252-test suite had zero failures/errors and one macOS-only skip. The default profile and four-name server environment checks passed, and the direct child could not read synthetic `CODEX_HOME/auth.json` or inherit a provider-key marker. The runner process had no egress guard; the probe made no provider request, and the HA jobs were skipped. This is targeted native x64 **PASS** evidence for one direct child only. MCP descendants, the full network/guard matrix, and either deployment remain unqualified; R-SEC-02 stays **FAIL**. See the [sanitized workflow artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-auth-deny-x64-52286683945.json).

The subsequent default-profile child matrix passed on the disposable OrbStack Ubuntu 24.04.5 ARM64 VM with stable Codex `0.180.0`, Node `24.20.0`, and Bubblewrap `0.9.0`. One direct `command/exec` child, its descendant, one synthetic MCP child, and its descendant denied the synthetic auth file, host filesystem marker, host PID, host IPC/Unix socket, IPv4/IPv6 loopback controls, DNS configuration, Docker socket, and provider/HA token names; capabilities were empty and all observed parent/child environment names stayed within the explicit allowlist. The child could read its parent procfs environment, but the inspected names excluded `ACCESS_TOKEN` and checked HA-token names; no values were retained. This proves an allowlisted environment in this test, not unreadable procfs. The synthetic MCP runtime reported connected with one tool. No model or HA request occurred. The outer Bubblewrap boundary is diagnostic and does not qualify the product network guard. R-SEC-02 remains **FAIL**, F0 **NO-GO**, and the Agent Worker disabled. See the [sanitized matrix artifact](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-arm64-20261228.json).

The final native x64 default-profile matrix dispatch passed its 259-test synthetic suite (one macOS-only skip), but Codex `0.180.0` returned typed RPC `-32603 / namespace_setup` from `thread/start` before creating a thread, selecting the default profile, or launching a direct or MCP child. It supplies no x64 child-isolation evidence. The one authorized HA Green SSH attempt separately stopped at the runner's occupied port `2222` before sshd or a listener started; no host key was pinned and no SSH authentication or App Server session occurred. The ephemeral HA key files were removed and the port was closed after cleanup. HAOS transport remains **BLOCKED**. See the [x64 diagnostic](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-matrix-x64-52293348565.json), the [HA attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-06.json), and [F0 validation](../docs/f0-validation.md).

The single approved native x64 alpha probe [52355596846](https://github.com/vypdev/habitat/actions/runs/52355596846) installed exact Codex `0.181.0-alpha.33` and passed package/license inventory, but the synthetic harness rejected `HABITAT_F0_EXPECTED_CODEX_VERSION` because its environment allowlist omitted that variable. App Server did not execute and no RPC was sent. Other reported synthetic boundary checks passed, but this harness failure is **FAIL** evidence for that path and says nothing about alpha runtime compatibility. The allowlist regression is fixed in source; the approval is consumed, so the runtime remains unverified. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52355596846.json).

A later no-auth container diagnostic on OrbStack ARM64 found that Docker `29.8.2`'s default seccomp profile denied Bubblewrap user-namespace creation. Narrow temporary syscall allowances supported only a minimal no-proc run; proc mounting remained denied, including with seccomp or AppArmor independently unconfined. The root cause is unknown, the temporary profiles are not product policy, and this result does not qualify a Worker container. Keep R-SEC-02 **FAIL** and F0 **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/bwrap-container-seccomp-diagnostic-arm64-20261228.json).

The Linux procfs mount rules and upstream Bubblewrap issue #738 remain plausible explanations for the separate OrbStack proc-mount denial. The latest x64 matrix also failed user namespace alone without proc, and its sanitized mount summary showed none of the seven checked proc overmounts. Outer procfs masking therefore cannot explain the shared x64 failure; the exact operation and errno remain unknown. Do not unmask all proc paths, bind outer procfs into the Worker, or relax host policy. If a restrictive nested container cannot satisfy the namespace requirements, evaluate the documented standalone Linux VM topology instead.

The renewed one-shot HA Green-to-runner workflow [52305523546](https://github.com/vypdev/habitat/actions/runs/52305523546) passed the 259-test native x64 suite but failed closed before listener startup because port `2222` was in use. No host-key pinning, SSH authentication, or App Server RPC occurred. Runner cleanup passed and HA Terminal removed the ephemeral key files. This is no transport evidence; R-SEC-03 remains **BLOCKED** for HAOS, R-SEC-02 remains **FAIL**, and the Agent Worker stays disabled. See the [sanitized attempt artifact](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-07.json).

Manual native x64 diagnostic [52314297276](https://github.com/vypdev/habitat/actions/runs/52314297276) passed 266 of 267 synthetic tests, with one macOS-only skip. Bubblewrap 0.11.1 passed direct and outer-boundary controls, then failed when nested under an unprivileged outer Bubblewrap (`namespace_setup`, 210 stderr bytes; effective capabilities empty inside the outer child). The probe did not run Codex or access credentials, models, HA, or external network. This reproduces the nested namespace failure but does not prove an AppArmor cause or satisfy R-SEC-02 / AC-52. R-SEC-02 remains **FAIL** and the Agent Worker stays disabled. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52314297276.json).

Follow-up native x64 run [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed direct and outer Bubblewrap controls, but all seven nested variants failed with `namespace_setup`, including user namespace alone without proc; errno remains unknown. This does not identify a cause or qualify a Worker child boundary. Stable Codex `0.180.0` run [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) failed at `thread/start` before launching a child, so it supplies no environment, filesystem, process, network, IPC, auth-storage, built-in-tool, or MCP-descendant isolation evidence. Upstream `0eeaeab` is only a source-level hypothesis; the alpha runtime has no result. HAOS transport remains **BLOCKED** after the authorized one-shot attempt was cancelled before runner assignment. R-SEC-02 remains **FAIL**, AC-52 is unmet, and the Worker must stay disabled. See the [sanitized diagnostic](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json) and [full gate record](../docs/f0-validation.md).

The next and final one-shot HA Green-to-runner attempt [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) passed 270/271 native x64 synthetic tests (one macOS-only skip) and installed locked stable Codex `0.180.0`, but failed before `sshd` startup because port `2222` was occupied. HA did not connect or send RPC; the one-use key files and runner runtime were cleaned up. The workflow log echoed only the ephemeral public key. This establishes no SSH transport or isolation evidence. HAOS transport remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

A no-auth diagnostic change now projects known Bubblewrap failures into fixed stderr signatures without retaining raw text or host paths. Ten focused tests passed, and the complete local suite passed 271/272 on macOS ARM64 with the Linux-only kernel check skipped. This validates only the reporting code. No new native x64 run has exercised the signature projection; R-SEC-02 remains **FAIL**. Codex issue [#48681](https://github.com/openai/codex/issues/48681) describes a similar nested Bubblewrap failure under Ubuntu's `unpriv_bwrap` profile on another host, so the AppArmor relationship remains a hypothesis, not a confirmed runner cause. See the [sanitized suite artifact](../spikes/f0/artifacts/f0-unit-suite-darwin-arm64-20261228-272.json).


### Follow-up evidence (2026-12-29)

Manual native x64 run [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) later passed the bounded alpha `0.181.0-alpha.33` initialize/initialized/thread-start probe with selected outer Bubblewrap controls. It sent no model catalog or turn, ran no tool child, used no provider authentication, and accessed no HA; the runner process itself had no egress isolation. This supersedes the earlier statement that no alpha runtime result existed, but it does not qualify child isolation or change the stable `0.180.0` pin.

The 2026-12-29 native ARM64 stable `0.180.0` default-profile run passed selected built-in and synthetic MCP child/grandchild checks under test-only outer Bubblewrap. It is bounded evidence for that probe configuration. The earlier `readOnly` auth-file/environment exposure remains a **FAIL** for its tested path; the later pass does not cover every built-in/MCP route, all children, product network guard, provider egress, or a deployment. Native x64 remains **FAIL** at `namespace_setup`, HAOS remains **BLOCKED**, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52591229626.json), [ARM64 follow-up](../spikes/f0/artifacts/codex-stable-0.180.0-default-profile-child-arm64-followup-20261229.json), and [F0 validation](../docs/f0-validation.md).

Manual no-auth run [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) on commit `835e25759a917788a56189ea303b30e1946ff391` passed the native Linux x86_64 synthetic suite: 282 tests, 281 passed and one macOS-only skip, in 2.434 seconds on Python `3.11.17`. Bubblewrap `0.11.1` passed the direct and outer-boundary checks. Host `unshare --user --map-root-user /usr/bin/true` and the same command inside the outer boundary both exited 1 with `EPERM`; the host and inner snapshots reported `apparmor_restrict_unprivileged_userns=1` and `unprivileged_userns_clone=1`. All seven nested Bubblewrap variants, including user namespace alone without proc, failed with the fixed `namespace_setup` / `user_namespace_permission_denied` projection. The outer child had empty effective capabilities and the bounded mount summary showed no checked proc overmounts. The runner did not run Codex, provider authentication, model listing, inference, HA, or external requests; it changed no host policy, retained no raw stdout/stderr, and had no process egress guard. The observations support a nested user-namespace restriction on this sampled runner but do not prove that AppArmor or either sysctl caused Codex `0.180.0`'s failure. Native x64 child isolation remains **FAIL**, HAOS remains **BLOCKED**, the Worker stays disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json).

Manual no-auth run [52610702774](https://github.com/vypdev/habitat/actions/runs/52610702774) passed the native Linux x86_64 synthetic suite. Its bind-only preflight found `2222` occupied and `2223` bindable on one runner. The probe did not call `listen`, connect to HA, or start any remote session; the HA SSH job was skipped. The one-shot SSH probe is prepared for fixed port `2223`, but the endpoint remains unstarted pending action-time approval. This is not HAOS transport evidence; R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/runner-ssh-port-preflight-x64-52610702774.json).

The approved alpha `0.181.0-alpha.33` x64 startup probe [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed initialize/initialized/thread-start and 41 selected outer-Bubblewrap checks, with no tool child, provider authentication, model, or HA. Stable `0.180.0` failed `thread/start` in run [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325). An earlier alpha pass [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) and the stable failure both recorded runner name `ubuntu-runner-3`, but this is not a controlled same-host A/B: no host fingerprint or matched environment snapshot was captured, and the exact failing path and errno remain unknown. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json) and [source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

Manual no-auth run [52611970853](https://github.com/vypdev/habitat/actions/runs/52611970853) passed the synthetic suite on native Linux x86_64 after the fixed-port update. All optional probes were disabled; the HA SSH job was skipped and no endpoint started. This verifies the synthetic change, not SSH reachability or transport qualification. R-SEC-03 remains **BLOCKED**, R-SEC-02 **FAIL**, and F0 **NO-GO**. See the [sanitized run summary](../spikes/f0/artifacts/f0-synthetic-validation-x64-52611970853.json).

The latest local standard-library run passed in the cached ARM64 F0 image on OrbStack with container networking disabled, a read-only root and workspace, non-root UID `65534`, and all capabilities dropped: 281 of 282 tests passed, with the macOS-only raster test skipped. This is synthetic test-suite evidence, not Agent Worker or deployment isolation evidence. A later read-only UI check confirmed Home Assistant Green with HAOS `18.4`, Core `2026.12.3`, Supervisor `2026.12.4`, and Frontend `20261125.7`; the separate read-only `ha info` record establishes `aarch64`. HAOS external Worker qualification remains **BLOCKED**. See the [suite artifact](../spikes/f0/artifacts/f0-unit-suite-orbstack-arm64-20261229-noegress.json), [latest HA UI observation](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json), [architecture/version record](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json), and [F0 validation](../docs/f0-validation.md).


Manual stable x64 follow-up [52627455548](https://github.com/vypdev/habitat/actions/runs/52627455548) passed all 282 native Linux x64 synthetic tests and initialized stable Codex `0.180.0` under outer Bubblewrap. An ephemeral thread started, but the `readOnly` built-in `command/exec` failed with `namespace_setup` before child evidence, and nested MCP status failed with zero tools. No provider authentication, model catalog, turn, inference, or HA access occurred; runner process egress was not isolated. This is **FAIL** for the tested child path, not proof of the specific namespace cause. R-SEC-02 remains **FAIL**, F0 **NO-GO**, and the Worker disabled. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-outer-bwrap-builtin-x64-52627455548.json).

The local OrbStack ARM64 stable-runtime image passed a repeat-build check and an initialize/initialized-only App Server probe inside a network-disabled, read-only, non-root container. The image locks Codex `0.180.0`, its ARM64 package, the pinned base image, and 45 Alpine package versions. This does not demonstrate child-process or provider-egress isolation and does not qualify standalone Compose or HAOS. Keep the Worker disabled while R-SEC-02 is **FAIL** and F0 is **NO-GO**. See the [sanitized image artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-image-arm64-20261229.json).

A stable Codex `0.180.0` ARM64 OpenSSH prototype passed selected synthetic checks for fixed-command key-only SSH, network-guard default-drop behavior through restart, synthetic auth-marker denial, process creation denial, and channel revocation. No actual HA or provider egress was involved. Because the test-only process sandbox denies children and uses test-only Core state, this evidence does not satisfy all-built-in/MCP-child isolation or product deployment gates. Keep R-SEC-02 **FAIL** and the Worker disabled. See the [sanitized artifact](../spikes/f0/artifacts/openssh-stable-runtime-protocol-arm64-20261229.json).

### F0 evidence update (2026-12-30)

The native ARM64 Compose probe [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) stopped before Docker server discovery because the runner could not find `docker`; no runtime or deployment isolation was exercised. The x64 stable built-in child path still has a `namespace_setup` failure, and the previous ARM64 `readOnly` child auth-file exposure remains unresolved. Therefore R-SEC-02 is **FAIL**, HAOS R-SEC-03 is **BLOCKED**, and the Agent Worker stays disabled. See the [gate status by target](../docs/f0-validation.md#f0-gate-status-by-target) and [sanitized ARM64 attempt](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

The one approved alpha child probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) passed its synthetic suite and alpha package inventory, but `command/exec` failed at `namespace_setup`; MCP reported `failed` and zero tools, with no child or grandchild report. The attempted child checks therefore give no credential-isolation pass. No provider auth, model catalog, turn, or HA request occurred; the runner process had no egress isolation. R-SEC-02 remains **FAIL**, the stable `0.180.0` pin is unchanged, and the Agent Worker stays disabled. See the [sanitized result](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json) and [target gate matrix](../docs/f0-validation.md#f0-gate-status-by-target).

Manual run [52679639301](https://github.com/vypdev/habitat/actions/runs/52679639301) passed the native x64 synthetic suite, but its selected ARM64 preflight found no Docker CLI in `PATH`, `~/.orbstack/bin`, or `~/.docker/bin` and stopped before the Docker server or Compose checks. No Codex runtime, provider auth, model, inference, or HA activity occurred. This adds no security-isolation evidence: R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, and the Worker remains disabled. See the [sanitized preflight](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52679639301.json) and [F0 validation](../docs/f0-validation.md).

Manual alpha startup run [52682208331](https://github.com/vypdev/habitat/actions/runs/52682208331) passed 41 selected outer-Bubblewrap checks around initialize/initialized/thread-start, but launched no tool child and used no provider auth, model, turn, or HA. Manual native ARM64 run [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) then stopped at preflight because no Docker CLI existed in `~/.orbstack/bin`, `~/.docker/bin`, `/usr/local/bin`, or `/opt/homebrew/bin`; daemon discovery, image build, and Compose were not reached. The alpha result does not qualify child isolation, and the ARM64 result is an environment **BLOCKED** finding. R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, and the Worker remains disabled. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52682208331.json), [ARM64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json), and [F0 validation](../docs/f0-validation.md).

A repeated read-only check from HA Green Terminal reached the existing `ubuntu.runner` TCP/22 service; TCP/2222 and TCP/2223 did not respond within two seconds. A later one-key `ssh-keyscan` observation on port 22 returned the same Ed25519 fingerprint as the earlier HA observation, which had matched a runner-local host key in workflow run 52186776222. That later check did not compare the endpoint against the current runner instance. No SSH authentication or session, HA API access, entity read, service call, file write, or configuration change occurred. This identifies endpoint continuity only; the daemon's effective authorized-keys path, restricted login, and HAOS Worker channel remain unqualified. See the [sanitized port record](../spikes/f0/artifacts/home-assistant-worker-ssh-readonly-connectivity-20261230-02.json), [host-key continuity check](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json), and [F0 validation](../docs/f0-validation.md).

Manual run [52687616484](https://github.com/vypdev/habitat/actions/runs/52687616484) completed a read-only runner-side SSH policy preflight. `sshd -T` returned the sanitized `host_key_read_unavailable` category, so the daemon's effective authentication, authorized-key, and forced-command settings remain unknown. The two candidate files from OpenSSH defaults were absent, but the probe did not verify those defaults are effective. It made no SSH connection or authentication attempt and read or wrote no key material. HAOS transport remains **BLOCKED** under R-SEC-03; see the [sanitized policy artifact](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230.json).

The read-only follow-up [52689058528](https://github.com/vypdev/habitat/actions/runs/52689058528) attempted a noninteractive `sudo -n` config parse after the runner-user attempt failed; both returned nonzero. The fallback's safe category was `other`, and no effective server settings were obtained. The job did not read or write authorized-key contents and opened no SSH connection. R-SEC-03 remains **BLOCKED** for HAOS; see the [sanitized follow-up](../spikes/f0/artifacts/home-assistant-runner-sshd-key-policy-preflight-20261230-02.json).

The one approved native x64 alpha child run [52700796796](https://github.com/vypdev/habitat/actions/runs/52700796796) installed exact `0.181.0-alpha.33`, started an ephemeral thread, then failed built-in `command/exec` at `namespace_setup`. MCP status was failed with zero tools and neither built-in nor MCP child/grandchild reports were produced. Outer-Bubblewrap checks therefore do not establish worker child isolation; the synthetic provider-token marker was supplied to the App Server but could not be evaluated at the child boundary. No provider authentication, model catalog, turn, HA request, or household data was used. The one-run approval is consumed; stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52700796796.json).

The current-head host-only x64 diagnostic [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) passed direct and outer Bubblewrap controls, but both host and inner unprivileged user-namespace probes failed with `EPERM`; all seven nested Bubblewrap variants returned the sanitized `user_namespace_permission_denied` category. The sampled host had `apparmor_restrict_unprivileged_userns=1`, and the inner process reported `unpriv_bwrap`; host profile files were unreadable, so the diagnostic does not establish AppArmor as the sole cause. No host policy was changed, and Codex/auth/model/HA/external network were not used. This confirms a required nested-namespace prerequisite is unavailable on that runner, but it does not show that Codex child isolation holds. Keep R-SEC-02 **FAIL** and F0 **NO-GO**; see the [sanitized result](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).

A second approved native x64 alpha child run [52707333584](https://github.com/vypdev/habitat/actions/runs/52707333584) again failed built-in `command/exec` at `namespace_setup` after an ephemeral thread started. MCP status was failed with zero tools; no built-in/MCP child or grandchild report exists. The synthetic provider-token marker was supplied only to the App Server, so child token denial remains unproven. No provider authentication, model catalog, turn, HA request, or household data was used; runner process egress was not isolated. This repeats the failure on `ubuntu-runner-3` but does not identify its cause or prove alpha/stable equivalence. Stable `0.180.0` remains pinned, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. The one-run alpha approval is consumed; see the [sanitized result](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52707333584.json).

### F0 evidence update (2026-12-30)

Native x64 diagnostic [52724484374](https://github.com/vypdev/habitat/actions/runs/52724484374) found direct and outer Bubblewrap success but host and nested user-namespace `EPERM`; all seven nested variants projected `user_namespace_permission_denied`. AppArmor's unprivileged user-namespace restriction was set on the sampled runner, but active host profiles were unavailable and causation is unconfirmed. No Codex child or external/provider/HA activity occurred. This does not satisfy child isolation: R-SEC-02 remains **FAIL**, HAOS and standalone Compose remain **BLOCKED**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52724484374.json).

The one approved alpha child attempt [52725790793](https://github.com/vypdev/habitat/actions/runs/52725790793) again failed built-in `command/exec` at `namespace_setup`; MCP status was failed with zero tools and no child or grandchild report. It used only synthetic markers and no provider authentication, model catalog, turn, or HA. This does not establish the synthetic provider-token marker was contained by a child. Native x64 child isolation remains **FAIL** and F0 remains **NO-GO**; the run-specific authorization is consumed. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52725790793.json).

The native x64 VM-host preflight [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) found that the runner user could not access its KVM device and had no QEMU or container engine. It created no VM or container and changed no policy. This leaves the deployment/child-isolation gate open; R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [sanitized result](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52728305868.json).

Manual native ARM64 Docker preflight [52732050379](https://github.com/vypdev/habitat/actions/runs/52732050379) found no Docker CLI in the configured paths, no `DOCKER_HOST`, and no local socket at six checked endpoints. It stopped before contacting a daemon or starting a runtime. This is **BLOCKED** deployment availability evidence, not an isolation pass or failure. Standalone ARM64 remains unqualified, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**; see the [sanitized result](../spikes/f0/artifacts/arm64-docker-local-socket-preflight-52732050379.json).

Second native x64 VM-host preflight [52734455924](https://github.com/vypdev/habitat/actions/runs/52734455924) found the same KVM permission and missing-QEMU/container-runtime block on `ubuntu-runner-3` as [52728305868](https://github.com/vypdev/habitat/actions/runs/52728305868) on `ubuntu-runner-4`. Neither created workloads or changed host policy. This narrows the available runner route but does not establish a pool-wide limitation or any child-isolation result. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**; see the [sanitized result](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52734455924.json).

Native x64 follow-up [52735670001](https://github.com/vypdev/habitat/actions/runs/52735670001) reproduced host and nested user-namespace `EPERM` on `ubuntu-runner-2`; direct and outer Bubblewrap controls passed, and all seven nested variants returned `user_namespace_permission_denied`. The sampled AppArmor setting and inner `unpriv_bwrap` category are consistent with a restriction, but active profiles were unreadable and causation remains unconfirmed. No Codex child or external/provider/HA activity occurred. This is diagnostic evidence, not an isolation pass; R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52735670001.json).

The current-head read-only VM preflight [52737945490](https://github.com/vypdev/habitat/actions/runs/52737945490) was assigned to already-sampled `ubuntu-runner-4`; `/dev/kvm` was not accessible to the runner user and QEMU/libvirt/container tools were absent. The suite passed on `ubuntu-runner-1`, but this did not qualify another VM host. Upstream `0.181.0-alpha.34` is a prerelease whose tag comparison with `.33` changes Cargo version metadata and TUI files, not sandbox source files. No `.34` runtime was tested; stable `0.180.0` remains pinned and R-SEC-02 remains **FAIL**. See the [sanitized preflight](../spikes/f0/artifacts/linux-vm-host-preflight-x64-52737945490.json), the [release](https://github.com/openai/codex/releases/tag/rust-v0.181.0-alpha.34), and the [tag comparison](https://github.com/openai/codex/compare/rust-v0.181.0-alpha.33...rust-v0.181.0-alpha.34).

The next approved one-shot alpha child probe [52746844007](https://github.com/vypdev/habitat/actions/runs/52746844007) repeated the built-in `command/exec` `namespace_setup` failure. MCP reported failed with zero tools; no child or grandchild report exists, so the synthetic provider-token environment marker was not evaluated at the child boundary. Outer-Bubblewrap controls passed selected synthetic checks, but they do not prove all built-ins or descendants are confined. No provider authentication, model catalog, turn, tool callback, HA request, or household data was used; runner process egress was not isolated during package retrieval. Native x64 child isolation remains **FAIL**, R-SEC-02 remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52746844007.json).

The latest approved alpha child probe [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) again initialized and started an ephemeral thread, then failed built-in `command/exec` at `namespace_setup`; MCP returned failed with zero tools and no child or grandchild report. Therefore the synthetic auth marker was not tested at the child boundary. The suite-side user-namespace preflight and AppArmor setting were observed on a job also labelled `ubuntu-runner-2`, but no host fingerprint was collected and causation is unproven. No provider authentication, model catalog, turn, callback, or HA was used; package retrieval egress was not isolated. R-SEC-02 remains **FAIL**, native x64 child isolation remains **FAIL**, the Worker remains disabled, and F0 remains **NO-GO**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).

### Pairing revocation when SQLite is unavailable (2026-12-30)

The focused synthetic pairing suite passed 16/16 tests on Darwin ARM64 / macOS `27.3.1` / Python `3.14.6`. New missing-store and non-private-store regressions show that revocation first disables admission, closes a registered session, blocks further session registration, and retains a pending barrier until an exact-generation revocation can be reconciled after store recovery. The stale-generation regression preserves the current session and scope. The coordinator barrier is in memory in this test adapter; product Core persistence across restart, product channel integration, and deployment behavior remain open. This does not change the F0 gate. See the [sanitized focused result](../spikes/f0/artifacts/worker-pairing-revoke-store-failure-darwin-arm64-20261230.json) and [proposed ADR-028](../docs/adr/028-capability-closed-agent-worker.md).
