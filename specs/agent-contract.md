# Codex agent contract

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-codex-runtime
- Owners: Habitat maintainers (proposed)
- Scope: Independent Agent Worker, App Server, authorized source access, typed tools, session lifecycle, and recovery.
- Required review gates: Architecture, security and privacy, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [Evidence ingestion and photo reconciliation](evidence-ingestion.md), [HTTP API, jobs, and revisions](api-and-jobs.md), [Security and privacy](security-and-privacy.md), [Reusable 3D asset catalog](asset-catalog.md).

Related decisions: [ADR-003](../docs/adr/003-codex-app-server-runtime.md), [ADR-018](../docs/adr/018-app-server-transport-and-isolation.md), [ADR-023](../docs/adr/023-architectural-agent-only.md), [ADR-027](../docs/adr/027-independent-agent-worker.md), and the proposed [ADR-028 capability-closed profile](../docs/adr/028-capability-closed-agent-worker.md). ADR-028 does not change this contract or F0 acceptance criteria until maintainers approve it.


## AI agent design with Codex App Server

Codex App Server is the initially selected runtime, subject to F0
qualification. It runs inside an independent Agent Worker with its own
identity, private storage, and explicit egress. Core owns home state,
conversations, jobs, authorization, consent, grants, the architectural
broker, proposal validation, and human publication. App Server owns planning,
turns, model interaction, and invocation of scoped tools. Habitat MUST NOT
reimplement its internal execution loop. The semantic model, evidence, and
revision history in Core remain authoritative.

The Agent Worker has no HA credentials, routes, inventory, bindings,
behavioral profiles, backend database access, Docker socket, or unrestricted
tools. It receives only minimum consented architectural DTOs and short-lived
grants over a typed private channel initiated by Core. It cannot initiate
arbitrary connections to Core, Home Assistant, or the LAN. ADR-027 selects
OpenSSH public-key authentication with a pinned host key and forced App Server
stdio command for the product transport. Product pairing integration,
durable key recovery, reconnect, complete runtime isolation, exact egress, and
deployment qualification remain open in
[ADR-027](../docs/adr/027-independent-agent-worker.md).

The agent may interpret documents and photographs, analyze evidence,
propose geometry and placements, model reusable assets, and help a user
refine the semantic model. It MUST surface discrepancies and missing
information. Unknown dimensions MUST remain unknown or be labeled
estimates. The agent MUST NOT bypass the broker, publish a revision,
query or control Home Assistant, or read its entities, devices, sensors,
state, registries, credentials, live bindings, or behavioral profiles.

```mermaid
sequenceDiagram
  participant U as Owner
  participant H as Core
  participant W as Agent Worker
  participant C as Codex App Server
  participant B as Core MCP broker
  participant D as Domain and persistence
  U->>H: Authorize one-time pairing
  H->>W: Initiate private authenticated encrypted channel
  W->>C: Start private JSON-RPC over stdio
  U->>H: Connect Codex
  H->>W: Request official account/login flow
  W->>C: account/read and account/login/start
  C-->>W: Device URL and code if permitted
  W-->>H: Safe login status and user-facing device code
  U->>U: Authorize through official browser flow
  U->>H: Message and consented source references
  H->>D: Persist job, conversation, lease, and scoped grant
  H->>W: Send minimum authorized context over established channel
  W->>C: turn/start
  loop Codex planning
    C->>W: Typed architectural tool request
    W->>B: Typed RPC inside established Core-initiated channel
    B->>D: Check grant, DTO schema, source scope, and draft CAS
    D-->>B: Authorized result and evidence references
    B-->>W: Sanitized typed result
    W-->>C: MCP result
    C-->>W: Progress and proposal events
  end
  W-->>H: Sanitized terminal events and typed result references
  H->>D: Reconcile durable ledger and validate proposal
  H-->>U: Diff, preview, clarification, and status
  U->>H: Separately authorize publication of validated revision
```

Core creates and revokes each turn grant. The worker channel carries only
versioned typed requests and responses with explicit scopes; it is not a
proxy to arbitrary Core routes. The broker performs authorization and DTO
validation before invoking architectural use cases. Habitat reconciles
results against its durable ledger and presents an untrusted proposal.
Publication remains a separate authorized operation in Core.

**Illustrative protocol contract.** Pin the generated artifacts and test against the selected App Server version. See the [platform contract notes](../docs/research.md#platform-contracts-and-verification).

| Operation | Purpose | Error or security behavior |
|---|---|---|
| `initialize` → `initialized` | Negotiate JSON-RPC over stdio. Distinguish responses, requests, and notifications. | Reject incompatible schemas. Set a timeout, monitor sanitized stderr, and reconcile before restart. |
| `account/read`, `account/login/start` | Read account status. Use `chatgptDeviceCode` where enabled, with an official key as an alternative. | Display the official `verificationUrl` and `userCode`. Show the short-lived sign-in code only to the authorized user. Keep access and refresh tokens out of the browser and logs. |
| `account/login/completed`, `account/updated` | Observe confirmation and check access with a harmless turn. | Follow the pinned cancellation and logout contract. Require separate consent for document egress. |
| `thread/start`, `thread/resume` | Start or resume an upstream runtime thread when supported. | Core conversation and job state are durable; upstream thread IDs are replaceable references. Do not assume thread recovery or silently replay private evidence. |
| `turn/start` | Send text and, with consent, `localImage`. Scope the context and grant. | Enforce server-side permissions and sandboxing. Observe the outcome before retrying uncertain effects. |
| `item/*`, `turn/*` | Consume deltas, tool calls, events, and reported usage. | Normalize and redact. Track a local cursor and omit private reasoning and secrets. |
| `turn/interrupt` | Cancel a turn by correlated identity. | Revoke the grant immediately and close processes and leases according to policy. |
| Approval requests | Distinguish runtime approval from domain review. | Reject approvals that would grant shell access, arbitrary network access, or privilege escalation. |
| MCP startup/status | Check the local server and its tools before accepting turns. | Fail closed on version or schema mismatch, any validation error, or a missing grant. |

The Agent Worker owns the private App Server configuration and official
authentication storage. The broker and durable grants remain in Core. Core
initiates the worker channel, binds each request to a home, conversation,
job, turn, source scope, draft revision, expiry, and fencing token, and
revokes the grant on cancellation or loss of authorization. The worker is
not a general route to Core. Keep the broker unavailable on the LAN except
through the selected private channel. V1 serializes draft-changing turns.
The editor and broker invoke the same validated architectural use cases.

### Agent Worker channel, pairing, and recovery

An authorized user creates a one-time, short-lived pairing authorization in
Core for one worker and one installation/home. Pairing binds a worker
identity to that home. Re-pairing, replacing a worker, or revoking it requires
an authorized Core operation. ADR-027 selects OpenSSH for the private channel:
Core pins the Worker host key and authenticates with an installation-specific
client key; the Worker exposes only a forced command that launches App Server
`--stdio`. Disable password and root login, PTY, client-selected commands,
forwarding, and tunneling. Core carries only the versioned typed worker
contract over this channel. SSH supplies authentication and encryption, not
process or network isolation. Product pairing, durable key storage/recovery,
revocation integration, and deployment qualification remain open. Do not
expose a public App Server endpoint or permit worker-initiated arbitrary
connections.

RPC messages use versioned explicit DTO allowlists. They carry no Home
Assistant data, credentials, routes, bindings, backend database access,
arbitrary paths, or arbitrary URLs. A source may cross only under explicit
scoped consent and only in its minimum authorized form. Each RPC is checked
against the durable grant and current draft state in Core; worker replies are
untrusted and sanitized before persistence or display.

Core persists conversation, job, grant, and proposal state. App Server thread
IDs are optional runtime references and do not authorize a retry. On worker
loss, cancellation, restart, or revocation, Core revokes the grant at once
and reconciles the ledger. Mark the operation `interrupted` if no effect is
uncertain, or `recovery_required` if an effect may have occurred. Require
reconciliation and explicit user intent before retry. Never silently replay
private evidence; require consent to be checked again before any new transfer.

The local Core backup excludes worker private keys, App Server auth, and all
Home Assistant credentials. A Core restore revokes active grants and marks
paired-worker identity for verification or re-pairing. Worker auth recovery
uses a separately selected backup and recovery policy. When the worker is
offline or egress is disabled, local editing, viewing, manual modeling,
geometry, and catalog work remain available, with a visible unavailable or
paused agent state.

F0 evidence note: the pinned App Server's experimental
`isolatedDynamicTools` policy was exercised on one developer macOS host. An
authenticated synthetic turn exposed exactly five dynamic architectural
functions and forwarded their requests through a host bridge to the HTTP MCP
broker with an actual thread/turn-scoped grant. This is a bounded spike, not a
change to this contract or a qualified deployment. The runtime API is
experimental, and the bridge and broker shared a host identity; full process,
filesystem, network, IPC, auth-storage, HAOS, and standalone Compose evidence
remains required. A separate cancellation turn ended with terminal
`interrupted` status and grant revocation; no streamed delta arrived before
the interrupt. See the [F0 result](../docs/f0-validation.md#isolated-dynamic-tools-broker-turn).

The F0 broker prototype has a versioned synthetic schema fixture at
[`spikes/f0/architectural_tool_schema_lock.v1.json`](../spikes/f0/architectural_tool_schema_lock.v1.json).
It locks the five prototype operations and is checked by
`test_architectural_tool_schemas_match_locked_f0_profile`. It does not amend
this contract, replace the runtime isolation requirements, or establish that
unneeded runtime routes are denied. [ADR-028](../docs/adr/028-capability-closed-agent-worker.md)
remains a proposal pending maintainer approval.

Static review of the pinned `0.180.0` source commit
[`cc8ab2e`](https://github.com/openai/codex/commit/cc8ab2ea5654c15673ca3095fee461c88429a0c3)
shows that `isolatedDynamicTools` selects a fixed dynamic-only router and
disables built-in/MCP/executor discovery paths. Managed hooks still remain in
the explicit-isolation session path, so the F0 profile must verify their
effective set is empty or disabled. This source review does not change the
contract or replace target runtime and deployment evidence.

A later no-model ARM64 worker probe connected App Server to the remote HTTP
broker using a private synthetic session token. The SQLite F0 adapter stored
only the token's SHA-256 digest and bound the session once to a thread-scoped
grant; the bridge exercised all five tools and verified source scope and
revocation. App Server had no child process and shut down cleanly. The runtime
did not expose the configured MCP server with `isolatedDynamicTools=true`, so
the remote-MCP probe used `false`; it did not test model-originated calls or
built-in capability isolation. This is spike evidence only and does not alter
the proposed contract or qualify either deployment target. See the
[remote-MCP worker result](../docs/f0-validation.md#remote-mcp-with-separate-websocket-worker).

A later no-auth OpenSSH prototype on OrbStack ARM64 pinned the synthetic
worker host key, authenticated a synthetic Core client key, enforced a forced
App Server stdio command, and sent only `initialize`/`initialized` to the
pinned App Server runtime. It denied mismatched host and client keys, remote
root login, PTY, direct TCP forwarding, and a requested remote command. After
synthetic Worker host-key rotation, Core rejected the old pin and connected after updating its
known-host entry. A synthetic client-key rotation rejected the old key,
accepted the replacement, and denied new sessions when the replacement was
removed. An active session survived key removal; synthetic durable grant
revocation denied a later broker call, closed the SSH session, and marked its
job `interrupted`. This was a local F0 harness callback, not product Core
integration or a streaming-turn cancellation test. A revocation-storage
failure still closed the channel and retained a retry-blocking `cancel_requested`
barrier. Product pairing and key recovery remain untested. A separate
test-only egress guard installed
IPv4/IPv6 input, output, and forward default-drop rules before Worker startup
and after restart; it blocked direct and DNS-resolved SSRF to reachable
synthetic Core, HA, and LAN controls, plus link-local metadata. The Worker
could not alter the firewall. OpenSSH is selected as the product transport
architecture, but these checks do not establish product pairing, active grant
revocation, recovery, provider egress, model-originated calls, or full
isolation. See the [OpenSSH result](../docs/f0-validation.md#deployment-qualification-matrix).

A test-only SQLite pairing registry was added on 2026-12-26. Its initial tests
covered short-lived single-use authorization, one-home scope, immutable worker
binding, one active worker per home, key-generation CAS, revocation, reconnect
denial, and SSH entry construction. The no-model ARM64 probe checked wrong-home
denial, code replay, code-digest-only persistence, private file modes,
host/client key rotations, and revoked-key reconnect denial. An established
SSH session survived key removal in that earlier probe. A later test-only
session coordinator disabled new sessions, persisted revocation, and closed
registered channels. The 2026-12-30 focused rerun passed 13 pairing tests; a
new regression reopened the SQLite registry after rotating both public keys,
recovered generation 3 and regenerated the known-hosts and forced-command
entries, then reopened after revocation and denied identity lookup. This is
synthetic public pairing-state recovery only. Private-key recovery,
backup/restore, product Core-to-Worker coordination, and integrated deployment
remain open.

On 2026-12-30, the authenticated HA Green Terminal resolved `ubuntu.runner`,
reached TCP/22, and received the same Ed25519 host-key fingerprint as the
earlier HA observation correlated to runner-local key evidence in run
52186776222. The current runner instance and the daemon's effective
authorized-keys path were not verified; no SSH authentication or session was
opened. This is reachability and fingerprint-continuity evidence only, not a
paired Worker channel. See the [sanitized observation](../spikes/f0/artifacts/home-assistant-worker-hostkey-continuity-20261230.json).

A separate direct App Server process smoke on native OrbStack ARM64 installed
Landlock ABI 10 and seccomp before `exec`. Parent positive controls opened a
synthetic auth marker and created/reaped a child; the App Server could not
open the marker or fork, denied a synthetic built-in `command/exec` request,
and exited cleanly on stdin EOF. No model, turn, auth, inference, or HA RPC was
sent. This does not change the proposed transport contract or qualify every
App Server built-in, tool child, or integrated deployment; the Agent Worker
remains disabled until all F0 gates pass. See the
[process result](../spikes/f0/artifacts/app-server-process-sandbox-arm64.json).

On 2026-12-27, a combined no-auth/no-model OpenSSH ARM64 probe ran the same
Landlock/seccomp policy from the forced-command launcher before App Server
exec. The policy denied a synthetic auth marker outside the runtime tree,
process creation, and a synthetic `command/exec` RPC while the host-pinned
SSH stdio session initialized and closed cleanly. All 103 recorded transport,
network, and sandbox checks passed. This does not demonstrate a typed Core
broker channel or MCP child execution: the current process policy prevents
App Server from launching any MCP child. Bubblewrap still reports unavailable
in the worker PATH. The result narrows the process boundary failure, but does
not alter this contract or qualify any deployment. See the
[integrated F0 result](../spikes/f0/artifacts/openssh-app-server-transport-arm64.json).

A later native Linux x64 manual probe used a test-only Bubblewrap launcher for
the MCP child. Its standalone `bubblewrap 0.11.1` namespace control hid a
synthetic marker, but the pinned alpha App Server failed before returning tools
or a child report. This does not qualify the runtime child boundary or change
the disabled-worker requirement. See the
[sanitized x64 result](../spikes/f0/artifacts/app-server-mcp-bwrap-x64.json).
Follow-up run `52119324812` passed 166/167 native x64 standard-library tests
with one macOS skip. The standalone marker control passed again, but the exact
direct launcher exited 127 without a child report and the App Server again
returned zero tools and no child report. No stderr was captured, so the direct
exit cause remains unknown. No auth, model, inference, or HA was used. This
supplies no child-isolation evidence and keeps the Worker disabled.
The next run `52121501710` passed 168/169 standard-library tests with one
macOS skip. Bubblewrap 0.11.1 passed the standalone marker control; the direct
launcher still exited 127, and the 195-byte stderr projection remained
`bwrap_error_unclassified`. The App Server step was skipped, so no child
report or boundary result was observed. It used no auth, model, inference, or
HA; the Worker remains disabled.
The next run `52122540332` passed 169/170 tests with one macOS skip. Bubblewrap
0.11.1 passed the standalone control, but the launcher again exited 127 with
the same 195-byte `bwrap_error_unclassified` projection. The new namespace
and payload-exec matchers did not identify it. App Server was skipped; no
child report was observed. The Worker stays disabled.

A later native x64 no-wrapper probe [52136652944](https://github.com/vypdev/habitat/actions/runs/52136652944)
used `--no-model` and still received `mcp_handshake_transport`, zero tools,
and no child report from the pinned App Server. No model selection, auth,
inference, or HA request occurred. The result shows the failure does not
depend on the model field; it remains a failed child-isolation probe. See the
[sanitized follow-up](../spikes/f0/artifacts/app-server-mcp-sandbox-linux-x64-followup.json).

A later approved one-turn run used the final OpenSSH Worker with the exact
twelve-host provider policy. The model completed one turn and called the five
declared Core broker tools in order. All 18 live-turn checks passed, including
the unpublished typed proposal, floor-grant scope, validation, clarification,
hostile synthetic evidence, and revocation/denial checks; no CONNECT was
denied. The turn took 17,286.733 ms. The full probe is recorded as failed
because a post-turn Docker exec in the auth-copy inspection failed without a
classified reason; container and network cleanup completed. This is one
synthetic broker-turn result, not a deployment gate pass. It does not qualify
all built-in or MCP children, streaming cancellation, recovery, workload
budgets, HAOS, or standalone Compose. See the
[sanitized result](../spikes/f0/artifacts/openssh-app-server-authenticated-turn-arm64-corrected.json)
and [F0 decision](../docs/f0-validation.md#deployment-qualification-matrix).

A later native Linux x64 no-auth/no-model run passed the exact five-tool MCP
startup under the test-only Landlock/seccomp child wrapper. The child report
observed ABI 8 and denials for the synthetic auth marker, filesystem,
process signaling, network, IPC, Docker socket, and HA-token names; synthetic
HTTP and Unix-socket controls were reachable before confinement. This does
not resolve the earlier unwrapped MCP-child auth-file leak or qualify all
App Server built-ins, tool descendants, the production worker policy, or a
deployment. The `vypdev` runner did not enforce process-level egress. Keep the
Agent Worker disabled. See the
[sanitized x64 artifact](../spikes/f0/artifacts/app-server-mcp-landlock-child-x64-run83.json).

Stable Codex `0.180.0` later passed the same native x64 no-auth/no-model
Landlock/seccomp MCP-child probe after `/usr/bin/python3` was explicitly
selected for the child. It reported the exact five tools and passed the
wrapper's selected auth, environment, process, network, IPC, Docker-socket,
and HA-token checks. This confirms the child interpreter-path cause for the
earlier wrapped stable handshake failure in this configuration, but does not
resolve the unwrapped auth-file leak, qualify every built-in/descendant, or
pass deployment gates. See the
[stable x64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-x64-run85.json).

Follow-up run [52149058285](https://github.com/vypdev/habitat/actions/runs/52149058285)
also passed the exact five-tool no-auth/no-model MCP-child slice with stable
Codex `0.180.0` under the test-only Bubblewrap `0.11.1` wrapper on native x64.
All 10 child checks and 13 Bubblewrap controls passed; the same-sandbox
descendant and IPv4/IPv6 denial checks were included. This supersedes the
earlier current-status description of Bubblewrap as a failing native x64
App Server path, but it does not identify the causes of the earlier failures.
It does not establish worker process egress isolation, all built-in/child
coverage, the production policy, or either deployment topology. The unwrapped
auth-file leak remains unresolved. See the
[stable Bubblewrap artifact](../spikes/f0/artifacts/app-server-mcp-bwrap-stable-x64-52149058285.json).

For each authorized modeling turn, Habitat creates a grant bound to its job with source scope, `home_id`, draft or `base_revision`, allowed operations, expiry, quotas, and a fencing token. The broker validates strict schemas, actor and scope, authorization and idempotency, draft version, evidence, and sizes. It denies identity changes, publication, and HA control. Each response records a result code and durable references. `request_clarification` pauses the job. A human response starts or resumes an authorized turn after reconciliation. Agent prose never executes as a command.

| Proposed internal tool | Essential input | Effect or output |
|---|---|---|
| `list_sources` | filters, cursor | Read metadata for enabled sources. |
| `inspect_page` / `render_crop` | `source_id`, page, bbox, dpi | Read consented text, vectors, or an image crop. |
| `search_evidence` | query, section, limit | Read citations with provenance and sensitivity. |
| `get_home_model` / `inspect_draft` | revision or draft | Read authorized architectural and catalog DTOs, dependencies, and version. HA data is inaccessible. |
| `propose_calibration` | dimension references, control points, units | Draft a transform matrix and residuals. |
| `detect_layout` | `calibrated_page`, floor | Draft segmented candidates. |
| `apply_layout_batch` | draft, `expected_version`, typed operations, evidence | Draft changes to walls, junctions, openings, and portals with an atomic diff. |
| `compare_floor_to_source` | `draft_id`, evidence | Read discrepancies and an overlay. |
| `validate_model` | `draft_id` | Read a report with severity levels. |
| `suggest_photo_location` / `compare_photo_to_model` | `image_id`, `room_id`, optional pose | Draft candidates or hypotheses. |
| `search_catalog` / `get_asset_revision` | query, category, filter, `asset_revision_id` | Read approved definitions and architectural metadata. |
| `propose_asset_definition` / `propose_asset_revision` | base, version, typed recipe, dimensions, materials, slots, evidence | Draft a new design or improvements as a new version (F4). |
| `compile_asset_preview` | `proposed_asset_revision_id` | Produce a validated, unpublished GLB and thumbnail. |
| `propose_asset_variants` | `base_asset_revision_id`, typed changes, evidence | Draft explicit variants. Similarity alone cannot replace an asset. |
| `propose_place_instances` | `draft_id`, `expected_version`, `asset_revision_id`, count, placements, evidence, `operation_key` | Draft N instances with identities and either poses or `pending_placement` status. |
| `propose_move_instance` / `propose_replace_instance_asset` | `instance_id`, `expected_version`, pose or revision, evidence | Draft a diff. Preserve identity for the same physical object. |
| `propose_upgrade_asset_instances` | `asset_revision_id`, `instance_ids`, `expected_version` | Draft a selective migration without reading bindings. |
| `compare_instance_photo` | `image_id`, `instance_id`, region | Read or draft similarity candidates and discrepancies (F4). |
| `propose_patch` | `base_revision`, typed operations, `evidence_ids` | Draft a diff. |
| `compile_preview` | validated `draft_id`, allowlisted options | Compile an unpublished mesh. |
| `request_clarification` | question, choices, blockers | Move the job to `awaiting_input`. |

The broker MUST NOT publish revisions or delete originals. A proposed
slot change may affect a binding. A separate application use case computes
that impact for the authorized UI and gives the agent only architectural
validation and instance references. The broker exposes no shell, eval,
Blender command, arbitrary fetch, or Home Assistant route. Agent text and
tool output MUST pass schema, authorization, draft version, and semantic
validation before changing a draft.

The [F0 isolation gate](security-and-privacy.md#f0-deployment-topology-and-isolation-gate) applies
to the agent process and built-in runtime capabilities, as well as the
broker. Verify filesystem, process, network, environment, and IPC
boundaries with synthetic fixtures on Supervisor/HAOS and standalone.
The environment MUST come from an allowlist that excludes
`SUPERVISOR_TOKEN` and every Home Assistant credential. No Docker socket
is allowed. Keep the Agent Worker disabled on any topology without passing
evidence. Treat instructions embedded in uploaded material as data.
Only authorized human approval through Habitat can publish a validated
revision.

**Attachments and egress.** Private evidence MUST have explicit, scoped
consent before reaching an external model provider. Extract the minimum
necessary pages or regions and redact personal information. Stage approved
images in bounded temporary storage with validated paths. Never expose
full document paths, secret paths, or unconsented data. Apply the same
egress checks to model-visible text and tool output. Revocation interrupts
affected turns, revokes grants, and prevents new reads and transfers.
Explain provider retention for data already sent and offer a sanitized
conversation when appropriate.

**Authentication and budgets.** Use verified App Server-managed ChatGPT authentication and device codes where supported, or a separate official API key configuration with opt-in billing. Poll account eligibility and record only reported usage. The proposed host limits are 80 tools per turn and one active mutating turn. Worker attempts and deadlines have separate limits. Pause with a checkpoint when a quota is reached. The visible history retains results and references. App Server owns its private runtime data.

**Recovery.** When a process is lost, reconcile the thread, turn, local state, and tool ledger. Validate the effects of any completed turn before recording a successful job. If the result is uncertain, set `recovery_required`, show the last checkpoint, and ask the user to resume. Deduplicate effects by turn, operation key, and intent hash. A reused key with a different intent is a conflict. UI closure leaves the job and agent running.

**Approved cancellation contract (F0, 2026-12-25).** A cancellation request
revokes the turn's grant immediately and prevents new tool calls. Set the turn
and job to `interrupted` when no effect is uncertain. If a tool effect may have
committed, set the job to `recovery_required`; reconcile the tool ledger before
the user can retry or resume. Do not retry an uncertain effect automatically.
`max_attempts: 3` includes the initial attempt, so the job can have at most two
retries.

F0 evidence: a bounded synthetic SQLite ledger now exercises the approved
attempt and cancellation transitions across a child-process exit and reopen.
Its eight tests pass on the developer host and pinned OrbStack ARM64 image.
It stores only IDs and lifecycle state, and is not connected to App Server,
the broker's in-memory grants, or product jobs. This evidence does not satisfy
the F1 durable job and draft contract.

**Pinned runtime evidence (F0, 2026-12-27).** The `0.180.0-alpha.5.1`
wrapper and six optional platform aliases are fixed in the committed npm lock
with SHA-512 tarball integrity and exact registry URLs. The locked ARM64
initialize-only probe passed with runtime egress disabled and matched the
installed wrapper and native binary against the pinned image inventory. An
exact 45-record APK inventory also matched that image. The Dockerfile does not
yet consume the npm lock and the APK inventory does not make a fresh Alpine
image build reproducible. One native x64 initialize-only run now used the
committed npm lock; CPU-baseline support, licensing, redistribution,
all-child isolation, and deployment qualification remain open. The alpha pin
is a provisional F0 probe target. See the [runtime
artifact](../spikes/f0/artifacts/app-server-protocol-startup-locked-arm64.json)
and [APK check](../spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json).

**Stable schema compatibility check (F0, 2026-12-28).** The exact stable `@openai/codex@0.180.0` package from the committed candidate lock generated 335 default JSON schema files identical to the checked-in files generated by `0.180.0-alpha.5.1`; the v2 bundle hash is unchanged. The four alpha-generated experimental overlay files were not compared and are not part of this stable compatibility result. The stable x64 runtime still fails before child startup, so schema compatibility does not close isolation or deployment gates. See the [sanitized schema comparison](../spikes/f0/artifacts/codex-stable-0.180.0-schema-compatibility-arm64-20261228.json).

The latest native x64 stable `0.180.0` probe passed selected test-only
`command/exec` and synthetic MCP child/grandchild checks under outer Bubblewrap
but did not request authentication, a model catalog, or a turn. It does not
close the recorded unwrapped auth-file exposure or qualify every runtime child.
See the [run artifact](../spikes/f0/artifacts/app-server-outer-bwrap-child-stable-x64-52183814778.json)
and the complete [F0 decision record](../docs/f0-validation.md).

**Runtime metadata reconciliation (F0, 2026-12-30).** An offline cross-check
matched all 45 name/version entries in the stable ARM64 candidate APK list to
the previously captured installed-package inventory; all 45 records carry a
raw license field, and both records use the same pinned Node Alpine base-image
digest. The stable npm lock digest also matches the native x64 inventory
artifact, which records 38/38 bundled source-manifest hashes and the bundled
voice notice and seven license files. This is metadata-consistency evidence
only: the candidate image was not rebuilt in this check, platform aliases were
not all installed, and license expressions/notices still need maintainer
review for dependency choice and redistribution. See the [sanitized
reconciliation](../spikes/f0/artifacts/stable-runtime-license-reconciliation-20261230.json).

**HAOS target inventory (F0, 2026-12-30).** Read-only UI evidence identifies
Home Assistant Green with HAOS `18.4`, installed Core `2026.12.3`, and
Supervisor `2026.12.4`. A read-only `ha supervisor info` follow-up confirmed
`aarch64`, healthy/supported status, and no Supervisor update available. No
configuration or software change occurred. This does not satisfy the external
Worker transport or isolation requirements. See the [UI
inventory](../spikes/f0/artifacts/home-assistant-about-readonly-20261230.json)
and [sanitized Supervisor follow-up](../spikes/f0/artifacts/home-assistant-supervisor-readonly-20261230.json).

**Alpha startup follow-up (F0, 2026-12-30).** One authorized native Linux
x86_64 run of Codex `0.181.0-alpha.33` passed `initialize`, `initialized`,
and ephemeral `thread/start`, confirmed the five synthetic broker schemas,
and passed 41 selected outer-Bubblewrap checks. It performed no provider
authentication, model listing, turn, or tool-child start, and does not qualify
stable `0.180.0` child isolation or either deployment. See the [sanitized
artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52670350955.json).

## Conversation and turn state

Conversation states are `creating, ready, active, interrupted, auth_required, archived, recovery_required`. App Server reports Codex turn state separately from Habitat job state. A successful `turn/completed` report alone grants no permission to publish and supplies no validation evidence.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-agt-04"></a>R-AGT-04 | F1 | Pin App Server and handle handshake, login, account status, model and reasoning selection, and revocation. | Show cancellation and ineligibility safely without automatic fallback. |
| <a name="r-agt-05"></a>R-AGT-05 | F1 | Correlate persistent threads, turns, interrupt requests, and sanitized events. | UI closure or restart preserves the thread and reconciles uncertain turns. |
| <a name="r-agt-02"></a>R-AGT-02 | F1–F3 | The agent MUST use the scoped architectural MCP broker and typed tool contracts. Habitat manages checkpoints, pausing, and review while App Server owns its execution loop. | Runtime failure preserves progress. Requests for privilege are denied. |
| <a name="r-agt-03"></a>R-AGT-03 | F3/F4 | Provide evidence, a typed diff, preview, and human confirmation for architectural and catalog proposals. | “Add a window” and “Repeat this lamp” produce proposals only. |
| <a name="r-agt-01"></a>R-AGT-01 | F1 | Use the initially selected Codex App Server runtime only after F0 qualification, with scoped consent, durable conversation state, a manual fallback, and visible status. | Authenticate, cancel, and model without HA. |
| <a name="r-agt-06"></a>R-AGT-06 | F1–F6 | The Agent Worker MUST NOT access Home Assistant data, operations, credentials, live bindings, or behavioral profiles in any phase. | Verify denial at the broker, channel, and runtime boundaries using synthetic fixtures, including under prompt injection. |
| <a name="r-agt-07"></a>R-AGT-07 | F0 gate; applies from F1 | Use one paired, private, Core-initiated typed worker contract on both deployment modes. Core owns durable state, grants, revocation, and recovery. | Revoke grants on cancellation or disconnect, reconcile uncertain effects, and never silently replay private evidence. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-06"></a>AC-06 | A wall edit requested in chat | Process it through the agent | Show a typed diff, affected dependencies, and evidence. The published revision remains available. |
| <a name="ac-10"></a>AC-10 | Codex or document egress disabled | Start a document turn | Send no private sources. Offer the manual local path. |
| <a name="ac-20"></a>AC-20 | A job exceeding its budget | A limit is reached | Pause at a checkpoint and require confirmation of a new budget. |
| <a name="ac-27"></a>AC-27 | Compatible App Server and an authorized device code flow | Complete official login | Verify the account without exposing credentials in the UI or logs or granting consent to document egress. |
| <a name="ac-28"></a>AC-28 | An active turn with a draft and an MCP response | Close and reopen the UI or lose the runtime | Retain jobs and drafts, reconcile uncertain results, and require an explicit retry of the turn. |
| <a name="ac-30"></a>AC-30 | A repeated operation key or an expired grant | Submit the batch | The same intent digest is idempotent, a different digest conflicts, and revoked or expired grants deny the operation. |
| <a name="ac-39"></a>AC-39 | A revoked runtime session with prior history | Start another task | Show expired permissions, require authentication again, and explain retention of already transferred data. |
| <a name="ac-60"></a>AC-60 | An unpaired worker and authorized Core user | Pair, reconnect, revoke, or replace the worker | Bind one worker to one home through a one-time authorization; Core initiates the private authenticated encrypted typed channel; revocation blocks later RPCs. |
| <a name="ac-61"></a>AC-61 | A worker disconnect, cancellation, restart, or uncertain response during a consented turn | Recover or retry | Core revokes the grant, reconciles durable job/proposal state, distinguishes `interrupted` from `recovery_required`, and does not replay private evidence without fresh consent. |

## Related acceptance scenarios

[AC-09](security-and-privacy.md#ac-09), [AC-17](security-and-privacy.md#ac-17), [AC-29](security-and-privacy.md#ac-29), [AC-31](security-and-privacy.md#ac-31), [AC-52](security-and-privacy.md#ac-52).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).

The latest no-auth native x64 nested-Bubblewrap diagnostic [52338674312](https://github.com/vypdev/habitat/actions/runs/52338674312) passed direct and outer-boundary controls, then failed all seven inner variants, including user namespace alone. It used no Codex or provider, so it does not qualify App Server child isolation or change the R-SEC-02 / R-AGT-07 F0 gate; R-AGT-01 still requires a qualified runtime. Keep the Worker disabled. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52338674312.json).

The later approved alpha startup probe [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed initialize, initialized, and ephemeral thread/start with the five synthetic broker schemas and selected outer-Bubblewrap checks. It did not launch a tool child, request a model, or use provider authentication or HA. An earlier alpha pass [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) and stable failure [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) both recorded runner name `ubuntu-runner-3`; the later alpha pass used `ubuntu-runner-2`. The matching name narrows one runner-selection difference but is not a controlled same-host A/B because no host fingerprint or matched environment snapshot was captured, and the exact failing path and errno remain unknown. R-AGT-01 and R-AGT-07 remain gated; R-SEC-02 stays **FAIL**, and the Worker remains disabled. See the [alpha result](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json) and [source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

The stable ARM64 package image now has a repeatable local build lock and passed only initialize/initialized protocol startup in an isolated synthetic container. No model or worker tool ran. This is packaging evidence, not proof that the Worker can safely execute built-ins or MCP descendants; keep the F0 worker disabled until all child and deployment gates pass. See [F0 validation](../docs/f0-validation.md#locked-stable-arm64-image-smoke-2026-12-29).

The stable ARM64 OpenSSH prototype passed 109 selected synthetic checks after resolving its platform-package path. It registered the five typed broker schemas on an ephemeral dynamic-only thread, rejected a built-in `command/exec`, and used no model inference or provider auth. This is transport and process-boundary evidence only: child creation was deliberately denied, and the Core broker path was test-only. It does not qualify all built-ins or MCP descendants; keep the F0 Worker disabled. See [F0 validation](../docs/f0-validation.md#stable-codex-openssh-prototype-follow-up-2026-12-29).

### F0 evidence update (2026-12-30)

The one approved alpha startup probe [52652794526](https://github.com/vypdev/habitat/actions/runs/52652794526) passed only `initialize`, `initialized`, and ephemeral `thread/start` with the five synthetic broker schemas; it launched no child and used no provider authentication, model, turn, or HA. The native ARM64 Compose probe [52654795838](https://github.com/vypdev/habitat/actions/runs/52654795838) then stopped before runtime startup because the runner lacked the `docker` executable. Neither result qualifies the typed product Core/Worker channel, all-child isolation, or a supported deployment. R-AGT-01 and R-AGT-07 remain gated, R-SEC-02 remains **FAIL**, and the Worker stays disabled. See the [current gate matrix](../docs/f0-validation.md#f0-gate-status-by-target) and [ARM64 attempt artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52654795838.json).

### Latest native x64 F0 evidence (2026-12-30)

Manual alpha run [52660866430](https://github.com/vypdev/habitat/actions/runs/52660866430) passed only initialize, initialized, and ephemeral thread/start for Codex 0.181.0-alpha.33, with the five synthetic broker schemas and selected outer-Bubblewrap checks. It launched no tool child and used no provider auth, model catalog, turn, HA, or household data. The stable 0.180.0 pin is unchanged.

A separate no-Codex diagnostic [52662807771](https://github.com/vypdev/habitat/actions/runs/52662807771) passed direct and outer Bubblewrap controls, but all seven nested variants failed with user-namespace permission denial; host and in-outer namespace probes returned EPERM. AppArmor's unprivileged user-namespace restriction was reported enabled on the sampled runner, but causation remains unproven. This narrows the runner-side hypothesis without qualifying Codex children. R-SEC-02 remains **FAIL**, R-AGT-01 / R-AGT-07 remain gated, and the Agent Worker stays disabled. See the [alpha startup artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52660866430.json), [namespace artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52662807771.json), and [F0 validation](../docs/f0-validation.md).

The one approved alpha child probe [52674876345](https://github.com/vypdev/habitat/actions/runs/52674876345) started an ephemeral thread, then failed the built-in child at `namespace_setup`; MCP status was failed with zero tools and no child/grandchild report. This establishes no child isolation pass and does not qualify the typed product Core/Worker channel. No provider auth, model catalog, turn, model-originated tool call, or HA access occurred; cleanup passed. R-AGT-01 and R-AGT-07 remain gated, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52674876345.json).

The subsequent approved alpha startup probe [52682208331](https://github.com/vypdev/habitat/actions/runs/52682208331) passed only `initialize`, `initialized`, and ephemeral `thread/start` with the five synthetic broker schemas and 41 selected outer-Bubblewrap checks. It did not launch a tool child or use provider authentication, a model, a turn, or HA. The ARM64 Compose probe [52683337974](https://github.com/vypdev/habitat/actions/runs/52683337974) could not start because `apple-silicon-runner-2` lacked the Docker CLI in the searched standard paths. Neither result qualifies the typed product Core/Worker channel, all-child isolation, or a supported deployment. R-AGT-01 and R-AGT-07 remain gated, R-SEC-02 remains **FAIL**, standalone ARM64 and HAOS remain **BLOCKED**, and the Worker stays disabled. See the [alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52682208331.json), [ARM64 artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52683337974.json), and [current gate matrix](../docs/f0-validation.md#f0-gate-status-by-target).

The one-shot native x64 alpha child probe [52746844007](https://github.com/vypdev/habitat/actions/runs/52746844007) again started an ephemeral thread but failed `command/exec` at `namespace_setup`; MCP reported failed with zero tools and no child or grandchild report. No provider auth, model catalog, turn, tool callback, or HA access occurred. This supplies no evidence that the worker's typed broker callbacks are isolated inside runtime children and does not qualify the product Core/Worker channel. R-AGT-01 and R-AGT-07 remain gated, R-SEC-02 remains **FAIL**, and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52746844007.json).
