# Deployment and operations

- Status: Draft
- Source baseline: Habitat 0.3.0-draft (2026-12-24)
- Catalog capability ID: habitat-deployment-operations
- Owners: Habitat maintainers (proposed)
- Scope: Deployment targets, observability, operational budgets, failure recovery, and migrations.
- Required review gates: Operations, architecture, and testing
- Open decisions: [Phase gates](../docs/roadmap.md#decisions-that-require-approval-or-evidence)

[Specification index](README.md) · [Architecture decisions](../docs/adr/README.md)

Related contracts: [HTTP API, jobs, and revisions](api-and-jobs.md), [Security and privacy](security-and-privacy.md), [Repository automation](repository-automation.md).


## Compatibility, migration, rollout, and rollback

### Two deployment targets, one Agent Worker contract

| Concern | Supervisor app on Home Assistant OS | Standalone container with Compose |
|---|---|---|
| UI and identity | Ingress-relative routes and verified proxy identity in the Core app | Loopback or an authenticated TLS proxy; private access may use a VPN |
| Core persistence | Private `/data` with supported backup and artifact manifest | Exclusive `/data` volume with authorized backup and restore |
| Home Assistant Adapter | Core app contains the trusted adapter and optional Supervisor Core proxy connection | Core service contains the trusted adapter and explicitly configured native endpoint |
| HA credentials | `SUPERVISOR_TOKEN` or approved dedicated credential stays in trusted adapter | Dedicated least-privilege credential stays in trusted adapter |
| Agent Worker | Separate Linux host or VM; never a second privileged Supervisor app | Separate identity, container, private volume, and network; stronger VM boundary supported |
| App Server and auth | Private to the external Agent Worker; isolated runtime and private official auth storage | Private to Agent Worker; same runtime contract and private auth storage |
| Worker channel | Core initiates a private authenticated encrypted typed-RPC channel to one paired worker | Same worker contract; no public App Server endpoint or arbitrary worker-initiated network |
| Geometry Worker | Bounded worker with no HA authority; placement may be separate | Bounded worker with no HA authority, network access, or Docker socket |
| Home identity | One persisted home; explicit reset or restore | Same contract with an exclusive volume |
| Health and recovery | Core readiness independent of worker; visibly report worker offline/revoked | Compose health checks with same semantics; worker loss revokes grants and reconciles jobs |
| CPU | HAOS/Core and external worker architectures qualified independently | AMD64 and ARM64 qualification pending; label emulated evidence |

For Linux x86_64, record the target CPU model and instruction flags and run
`initialize` on the exact pinned App Server before claiming runtime support.
An architecture label or `--version` output alone does not establish CPU
compatibility. The current upstream x86_64-musl release workflow includes
App Server startup checks on QEMU CPU profiles without AVX or BMI2; this is
not qualification evidence for Habitat's pin or deployment.

The Supervisor package uses Ingress, its own artwork, and deployment
instructions. Administration does not require public internet exposure. The
package MUST NOT mount the Docker socket or Home Assistant's `/config`. If F5
uses the Core proxy and the selected Supervisor version supports it, request
only `homeassistant_api` for that connection. Keep the optional connection off
until authorized. `SUPERVISOR_TOKEN` grants Core administrator access through
the proxy. Keep it in the trusted HA Adapter and exclude it from the Agent
Worker, Geometry Worker, and browser.

**F0 Supervisor topology finding and selected design.** Current Home Assistant
app documentation defines an app as one Supervisor-managed container. S6
overlay may supervise multiple programs in that container, while the
Supervisor connects all app containers to a shared internal network with
Core, Supervisor, and other apps. Inter-app ports are reachable without a
separate permission. The manifest does not expose a per-process network or
IPC namespace setting. Separate UIDs and private file permissions therefore
do not establish the needed isolation inside an app; a second app shares the
network too. [ADR-027](../docs/adr/027-independent-agent-worker.md) selects a
separate Linux host or VM for the HAOS Agent Worker. This avoids placing the
worker in the Supervisor trust domain, but the channel and complete topology
still require actual qualification. It is not a security pass. See the
[F0 contract review](../docs/f0-validation.md#supervisor-app-topology-constraint-official-contract-review-2026-12-26)
and [ADR-018](../docs/adr/018-app-server-transport-and-isolation.md).

A test-only pairing registry was exercised in the no-model OrbStack ARM64
OpenSSH probe. The latest focused Darwin ARM64 / Python 3.14.6 rerun passed
13/13 tests for single-use short-lived codes, one-home scope, immutable Worker
binding, one active Worker per home, generation-based key rotation, private
state-file modes, revocation, active-session closure, and storage failure.
Reopening the SQLite registry recovered the rotated public keys and recreated
the known-hosts and forced-command entries; revocation remained effective
after another reopen. This verifies public pairing-state persistence only.
It does not prove private-key recovery, backup packaging, product Core
coordination, or an integrated deployment lifecycle.

OpenSSH public-key stdio is selected as the product worker transport, but no
production worker channel or deployment is qualified. The synthetic prototype
in the [F0 record](../docs/f0-validation.md#deployment-qualification-matrix)
passed selected host-key, public-key, forced-command, and forwarding checks
on OrbStack ARM64, but it does not qualify either deployment. Its latest
no-model run rotated synthetic host and client keys. Core rejected the old
host-key pin and connected after updating its known-host entry. The old client
key was rejected, the replacement authenticated, and new sessions were denied
after removal. An active session survived key removal; synthetic durable grant
revocation denied a later broker call, closed the SSH channel, and marked the
job `interrupted`. A storage-failure case still closed the channel and
preserved a retry-blocking `cancel_requested` barrier. This was a test-only
callback, not product Core integration or cancellation during a streaming
turn, and it did not exercise a pairing/recovery flow. A separate test-only
network-guard sidecar installed IPv4/IPv6 input, output, and forward
default-drop rules before Worker startup and after guard restart. After
positive controls proved synthetic Core, HA, LAN, and internal DNS reachable,
the guard denied direct and DNS-resolved Worker-originated connections plus
link-local metadata. Neither the Worker UID nor its container root context
could change the rules. Provider DNS forwarding, provider egress, one-time
pairing, product grant-revocation integration, key recovery, and channel
reconnect remain unqualified.

The corrected ARM64 run records guard policy before Worker startup and after
guard failure/restart, with Core/HA/LAN and DNS positive controls and denied
Worker egress. The Worker has no network-administration capability or Docker
socket; IPv6 is disabled on the internal network. Provider egress and full
deployment lifecycle remain **BLOCKED**. See the [run-specific artifact](../spikes/f0/artifacts/openssh-app-server-preflight-arm64-20261228.json).

A local OrbStack ARM64 Compose slice installed stable Codex `0.180.0` from
the committed candidate lock with `npm ci --ignore-scripts`. It connected the
five synthetic tools and passed selected Landlock/seccomp child denials; the
only allowed external destination was `registry.npmjs.org:443`. The run
recorded Docker Engine 29.8.2 and Compose 5.5.0 and removed all project
containers and networks. It remains a no-model test harness, not a Habitat
deployment: no Core/HA Adapter/Worker pairing, durable state, runtime network
policy, provider egress, or lifecycle recovery was exercised. See the
[sanitized F0 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-lock-arm64.json).

A native x64 `workflow_dispatch` installed the same candidate lock and
verified `@openai/codex-linux-x64@0.180.0-linux-x64`, then passed the no-model
five-tool MCP child slice with selected Landlock/seccomp denials. This is
runtime-package evidence only: the runner had no process-level egress guard,
and the probe did not deploy Core, the HA Adapter, or an Agent Worker. See the
[sanitized x64 result](../spikes/f0/artifacts/codex-stable-0.180.0-mcp-landlock-lock-x64-52173333264.json).

A later native x64 inventory run used the same committed stable runtime lock
and verified the actual `0.180.0` Linux x64 package manifests and all 38
source-manifest file hashes. It recorded, without copying license contents,
the bundled voice notice and seven license-file hashes. This proves package
integrity metadata for that x64 bundle, not full worker isolation, a fresh
image build, base-image dependency closure, notice reconciliation, or
redistribution approval. See the [sanitized inventory](../spikes/f0/artifacts/codex-stable-0.180.0-license-inventory-x64-52309947557.json).

The latest native x64 PR run [52233882086](https://github.com/vypdev/habitat/actions/runs/52233882086)
passed the synthetic suite and 31 loopback OpenSSH checks. Its stable Codex
`0.180.0` built-in child failed before producing a child report; the separate
test-only MCP child passed selected controls. The HA-to-runner SSH job was
skipped, so this run did not deploy or connect an external Worker. Runner
process egress remained unisolated. Keep standalone and HAOS Worker deployment
qualification blocked until the complete runtime and topology gates pass. See
the [sanitized run result](../spikes/f0/artifacts/f0-pr-52233882086.json).

Read-only checks from the authenticated Home Assistant Green terminal resolved
`ubuntu.runner`, reached TCP port 22, and returned the same Ed25519 host key in
two scans. A native x64 `vypdev` job later confirmed that the resolved endpoint
matched one of its current runner interfaces. These observations correlate a
currently reachable endpoint with a runner; they do not prove that the runner
is persistent across job or host restart, authenticate SSH, deploy a Worker,
or qualify the HAOS topology. See the [sanitized HA reachability
result](../spikes/f0/artifacts/home-assistant-worker-ssh-reachability-20261228.json)
and [interface correlation](../spikes/f0/artifacts/home-assistant-ubuntu-runner-interface-correlation-20261228.json).

A later no-listener manual preflight in [run 52270556359](https://github.com/vypdev/habitat/actions/runs/52270556359)
passed the native x64 synthetic suite (251/252; one macOS-only skip), found
port 2222 in use and port 2223 bindable on the selected runner instance, and
skipped both HA SSH jobs. It made no remote connection. This does not establish
HA reachability or persistent runner availability and does not qualify the
external Worker. See the [sanitized preflight result](../spikes/f0/artifacts/runner-ssh-port-preflight-20261228-manual-02.json).

Do not treat an internal shared Docker network as directional isolation; a
topology-specific firewall or network policy must block new Worker-originated
connections while preserving the established Core channel and approved
provider egress. The two built-in OrbStack bridge variants also did not
provide that directionality; see the
[F0 comparison](../spikes/f0/artifacts/openssh-network-directionality-arm64.json).

Before enabling the Agent Worker on either target, run the blocking
[F0 isolation gate](security-and-privacy.md#f0-deployment-topology-and-isolation-gate).
Verify effective environment, filesystem, process, network, IPC, auth-storage,
built-in-tool, MCP-child, channel, and broker boundaries with reachable
synthetic fixtures. For HAOS, qualify the integrated Supervisor Core/HA
Adapter plus the external Linux worker. For standalone, qualify the complete
Compose deployment. If a target cannot enforce every boundary, keep the agent
disabled there and retain manual modeling. Repeat the credential and adapter
isolation check with the approved F5 connection. F1–F6 MUST NOT perform Home
Assistant writes.

The Codex Agent Worker is the F0 worker exception selected by ADR-027. Other
remote workers, metric capture, mobile capture, and distributed processing
remain deferred to F7+. Keep Core's initial database on one node and do not
place SQLite WAL on a shared network filesystem.

### Versioning and migrations

- Version the application separately from REST, MCP, the schema, compiler, and tool contracts. Pin the App Server binary and its matching protocol artifacts after qualification.
- Establish the supported Home Assistant release and command matrix only after verification. Document missing permissions and degraded behavior per deployment mode.
- Order SQLite migrations and apply them transactionally where possible. Back up before migration and preflight compatibility. Test upgrades from the previous release and from earlier releases where supported. Explicitly block writes or enter a documented read-only mode for unknown future schemas.
- Keep model migrations deterministic and preserve historical snapshots and digests. A migration creates a new revision. If a prototype uses inline meshes, migration MAY create asset definitions, revisions, and instances, preserving physical identity. Deduplicate only compatible verified artifacts. Do not copy bindings to newly created instances.
- Recompile derived artifacts from validated model data. Include a versioned manifest in portable exports. Lossless IFC round-tripping is outside the initial contract.
- Verify upgrades before offering stable or edge releases. Roll back to an earlier image only if its schema is compatible. Otherwise obtain explicit approval to restore a snapshot and explain what changes since its creation would be lost.
- F1–F4 keep modeling independent of Home Assistant. F5–F6 are read-only against it. Human-triggered controls belong to separately approved F7+ work. Disable optional risky capabilities by default.

## Observability and operational UX

Record structured logs with correlation, job, step, and attempt identifiers,
safe errors, and duration. Exclude private evidence, prompts, and secrets.
Separate process health from storage and migration readiness. Keep the
manual editor usable when optional Codex or Home Assistant connections
are degraded. Propose local metrics for latency, queue depth, retries,
reported inference usage, artifacts, disk pressure, stale observations,
denied requests, and optional GPU usage. Provide sanitized diagnostics
and alerts for disk limits, expired leases, and failed backups. A smoke
check must verify the expected result as well as process exit status.

F0 calibrates these starting values on a proposed x86_64 or ARM64 host with 4 vCPU, 8 GiB RAM, SSD storage, and remote model inference.

| Budget | Initial target or control |
|---|---|
| PDF | 512 MiB and 1,000 pages per source, one active mutating turn per home, incremental indexing |
| Image | 25 MiB, at most 32 megapixels decoded, lazy crops and thumbnails |
| Disk | Configurable home quota, initially 5 GiB. Warn at 80% and stop writes above 95%. |
| Job | Initial local deadline of 45 minutes and checkpoints per stage or page. `max_attempts: 3` means three attempts total: one initial attempt and at most two retries. |
| Worker | At most two extraction processes and one compilation process subject to memory. Proposed limit of 2–4 GiB per worker, subject to F0. |
| Local API | p95 below 300 ms for metadata reads without upstream calls. Excludes streams and compilation. |
| Synthetic 493-page vector PDF | Index metadata and select pages locally in under five minutes. Measure separately from OCR and model inference. |
| Compilation | Under 90 seconds for a synthetic four-floor home and a GLB under 50 MiB without heavy textures |
| Viewer | 30 FPS on desktop and 20 FPS on mobile for the reference scene, using LOD where needed |
| HA state | WebSocket snapshot and deltas, 20-second ping, 30-second disconnect grace period, backoff up to 120 seconds. Use sensor-specific TTL and separate connection freshness from `last_changed`. |
| Projection | Initial p95 below 500 ms after receiving an HA delta, excluding upstream sensor or network time. Bound coalescing and preserve the latest observation. |
| Catalog | Initial limits of 25 MiB per local GLB and 2,048 px per texture edge. Target 100,000 triangles per interactive asset, subject to LOD and measured limits. |
| Reuse | Benchmark 100 instances of 10 assets with independent state. One blob per digest, no recompilation on placement or state delta. Target local preview p95 below 300 ms with cached assets. |
| Internal MCP | Initially 100 results or 100 KiB, 15-second read timeout, configurable rate limit, and no public port or HA access |
| Backup | Proposed 24-hour RPO and under 30-minute RTO for a synthetic home. Measure a larger dataset. |
| Audit | Default 90-day retention, with configurable rotation and limits |
| AI egress | Off by default. Consent per source, deadlines per turn and job, and an initial limit of 80 tool calls per turn. Report provider limits and usage when available. |

These figures are proposed targets. Profile low-power and homelab deployments separately before committing to hardware requirements. The host needs resources for App Server, extraction, and geometry. LLM inference is remote.

## Failure, recovery, and cleanup

| Failure or partial state | Retained state and recovery |
|---|---|
| Encrypted, malformed, or oversized PDF | Quarantine input and return a safe error. Require an authorized readable file. |
| Ambiguous OCR or insufficient scale | Set `awaiting_input`, retain candidates, and request calibration. |
| Mirrored plan or uncertain variant | Block automatic selection. Show an overlay and ask the user to confirm the variant. |
| Codex session, quota, or entitlement problem | Require authentication or pause at a checkpoint. Offer an explicit retry. |
| App Server crash or incompatible version | Interrupt turns, revoke grants, and reconcile the ledger. Set `recovery_required` for uncertain effects. |
| Browser closes | Keep the job running and let the user resume from the persisted SSE cursor. |
| Invalid profile or missing clip | Preserve geometry and show unknown or a static indicator. |
| Simulation ends | Discard simulated state and fetch a new live snapshot. |
| Proposal fails validation | Return a report and retain the prior published revision. |
| Worker or host fails | Reclaim the expired lease and resume from a checkpoint without repeating committed effects. |
| Disk fills | Stop ingestion and compilation. Keep the prior revision readable and offer controlled cleanup. |
| HA offline or denied | Keep architecture and catalog available. Show stale or unknown observations and reconnect through the native adapter. |
| Similar or duplicate asset | Show candidate matches and differences. The user chooses reuse, a variant, or a new definition. |
| Invalid asset blob or resource limit reached | Quarantine input, retain the previous version, and block approval. |
| Asset used by other revisions | Retire it from selection. Keep the blob and expose dependent references. |
| Upgrade changes a slot or pivot incompatibly | Show a preview and diff. Keep the prior revision until approved and mark the binding pending review. |
| Count known but poses unconfirmed | Retain pending-placement instances and ask for poses. |
| Access revoked or scope changed | Invalidate affected tokens, caches, and streams before the next operation. |
| Incompatible migration | Back up first and block writes. Roll back the image only with a compatible schema. |
| Source deletion | Show dependent revisions and retention choices and mark deleted evidence as unavailable. |
| Cancellation | Revoke the grant immediately and stop new calls. If no effect is uncertain, set `interrupted`; if an effect may have committed, set `recovery_required` and reconcile before any retry or resume. |

Domain errors include `AMBIGUOUS_VARIANT`, `CALIBRATION_MISSING`, `GEOMETRY_CONFLICT`, `SOURCE_INVALID`, `REVISION_CONFLICT`, `BUDGET_EXHAUSTED`, `AGENT_RUNTIME_UNAVAILABLE`, `HA_DENIED`, `HA_UNAVAILABLE`, `SCHEMA_UNSUPPORTED`, `ASSET_REVISION_CONFLICT`, `ASSET_IN_USE`, `ASSET_INVALID`, `PLACEMENT_PENDING`, `BINDING_REVIEW_REQUIRED`, `ARTIFACT_INTEGRITY_FAILED`, and `JOB_LEASE_LOST`. Retry transient errors only. Input and authorization errors require correction. An upstream timeout leaves credential and entity validity unresolved.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-ops-01"></a>R-OPS-01 | F1–F3 | Support backup, restore, health, readiness, cancellation, and diagnostics. | Restore and compare digests successfully with secrets excluded by default. |
| <a name="r-ops-02"></a>R-OPS-02 | F0 gate; applies from F1 | Keep Core useful offline from the Agent Worker and recover paired-worker state safely. | Worker loss leaves local editing/viewing available; Core restore excludes worker/App Server/HA secrets, revokes grants, and requires worker identity verification or re-pairing. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-19"></a>AC-19 | A synthetic sensitive PDF and a proposed backup or export | Back up or export | Exclude credentials and data disallowed by the selected export policy. Verify manifest checksums and test an authorized restore. |
| <a name="ac-24"></a>AC-24 | Clean HAOS Core plus external Linux Worker and clean standalone Compose installation | Run F1 and F3 smoke checks | Demonstrate Core setup, worker pairing, official login, disconnect/reconnect, synthetic import, job execution, revision, GLB, and restore. HA remains optional. |
| <a name="ac-62"></a>AC-62 | Paired Agent Worker becomes offline or egress is disabled | Continue local work | Manual editing, viewing, geometry, and catalog operations remain usable; agent state is clearly unavailable or paused and no grant remains active. |
| <a name="ac-63"></a>AC-63 | Core backup is restored to the same or replacement host | Resume agent use | Backup contains no worker private key, App Server auth, or HA credential; active grants are revoked and the worker must be verified or paired again. |

## Related acceptance scenarios

[AC-08](api-and-jobs.md#ac-08), [AC-20](agent-contract.md#ac-20), [AC-23](api-and-jobs.md#ac-23), [AC-28](agent-contract.md#ac-28), [AC-51](home-assistant-integration.md#ac-51), [AC-58](api-and-jobs.md#ac-58).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).

A native OrbStack ARM64 test of stable Codex `0.180.0` passed exact package
installation and App Server initialize, then failed `codex sandbox` and the
built-in `command/exec` child during namespace setup without a child report.
The configured synthetic MCP child also reported `failed`. This was a
no-auth/no-model diagnostic with only `registry.npmjs.org:443` allowed through
a proxy; the runtime container was non-privileged, read-only, had all
capabilities dropped, no Docker socket, and cleanup verified zero containers
and networks. This confirms built-in isolation remains **FAIL** on ARM64. See
the [sanitized result](../spikes/f0/artifacts/codex-stable-0.180.0-builtin-child-arm64.json).

The latest native x64 nested-Bubblewrap diagnostic [52608234368](https://github.com/vypdev/habitat/actions/runs/52608234368) passed the direct and outer-boundary controls, then failed all seven nested variants with `namespace_setup`, including user namespace alone. Host and inner user-namespace probes returned `EPERM`; no Codex, auth, model, inference, HA, or external network was used, and no host policy changed. This supports a nested user-namespace restriction on the sampled runner but does not prove its cause or qualify a deployment. R-SEC-02 remains **FAIL** and F0 remains **NO-GO**; see the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52608234368.json) and [full validation record](../docs/f0-validation.md).

The one-shot HA Green-to-runner workflow [52342859658](https://github.com/vypdev/habitat/actions/runs/52342859658) did not establish the external Worker transport: the runner's port-`2222` bind preflight failed before sshd started, and HA sent no connection or RPC. Cleanup removed the runner runtime and HA one-use key files. HAOS external-worker operation remains **BLOCKED**; local/offline behavior does not alter this gate. See the [sanitized attempt](../spikes/f0/artifacts/ha-green-openssh-app-server-attempt-20261228-10.json).

Manual native x64 alpha run [52613192760](https://github.com/vypdev/habitat/actions/runs/52613192760) passed initialize/initialized/thread-start and the five synthetic tool schemas under selected outer-Bubblewrap controls; it ran no model turn or child and used no provider authentication or HA. Stable failure run [52325691325](https://github.com/vypdev/habitat/actions/runs/52325691325) and earlier alpha pass [52591229626](https://github.com/vypdev/habitat/actions/runs/52591229626) both recorded runner name `ubuntu-runner-3`; a later alpha pass used `ubuntu-runner-2`. No host fingerprint or matched environment snapshot was captured, so this is not a controlled same-host A/B and does not establish cause. The stable x64 isolation gate remains **FAIL**; standalone and HAOS deployment gates remain **BLOCKED**. See the [sanitized alpha artifact](../spikes/f0/artifacts/codex-alpha-thread-start-x64-52613192760.json) and [source comparison](../spikes/f0/artifacts/codex-bwrap-deny-read-upstream-diff-20261229.json).

The local stable Codex ARM64 image smoke passed the synthetic suite and initialize/initialized-only App Server startup after two clean builds produced the same image config digest. It used no provider auth, model, turn, HA, or external traffic during runtime checks. The result does not deploy Core, the HA Adapter, or an external Worker, and does not qualify the Compose topology or HAOS. Keep those deployment gates separate and blocked as recorded in [F0 validation](../docs/f0-validation.md#locked-stable-arm64-image-smoke-2026-12-29).

The stable ARM64 OpenSSH prototype passed a selected synthetic guard and transport slice, including policy installation before Worker creation, restart, and failure. It used Docker internal controls for synthetic Core, HA, and LAN and did not connect to the actual Home Assistant endpoint. The worker image ran only on local OrbStack and the Core state was test-only; no external Worker deployment or HAOS transport qualification resulted. Keep the two deployment gates blocked until their real topologies pass independently. See [F0 validation](../docs/f0-validation.md#stable-codex-openssh-prototype-follow-up-2026-12-29).

The next native ARM64 preflight [52702152996](https://github.com/vypdev/habitat/actions/runs/52702152996) selected `apple-silicon-runner-1` and again found no Docker CLI across the four configured paths. The x64 synthetic suite passed, but daemon, Compose, build, and App Server checks did not run. This remains a runner availability **BLOCKED** result; standalone ARM64 and HAOS are not qualified and F0 remains **NO-GO**. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52702152996.json).

The local macOS ARM64 recovery attempt checked a separate workstation path, not the runner. Its exact cask-checksummed OrbStack DMG failed code-signature verification; Homebrew reinstall could not update a root-owned global Docker link without an interactive admin prompt. No runtime was launched and the temporary image was removed. This remains environment **BLOCKED** evidence and does not qualify standalone Compose. See the [sanitized preflight](../spikes/f0/artifacts/orbstack-local-launch-preflight-20261230.json).

The read-only 2026-12-30 organization runner inventory found two idle ARM64 runners with the same generic labels and no Docker-specific routing label. Habitat's recent preflights found no usable Docker client on runner 1 and no client or socket on runner 2. A successful `homeassistant-gateway` Docker job on runner 1 from 2026-10-25 is historical, and its `prepare-docker` action checks an existing client/daemon rather than installing one. Keep standalone ARM64 **BLOCKED** until a native `linux/arm64` Docker server is provisioned and the locked Compose slice passes. See the [sanitized inventory](../spikes/f0/artifacts/vypdev-arm64-runner-inventory-20261230.json) and [F0 validation](../docs/f0-validation.md).

The native x64 host-only diagnostic [52705718040](https://github.com/vypdev/habitat/actions/runs/52705718040) passed direct and outer Bubblewrap controls but found `EPERM` for unprivileged user namespaces and for every nested Bubblewrap variant. It did not change host policy or run Codex. The sampled runner cannot currently supply this namespace prerequisite; AppArmor causality is unproven, and this result does not qualify a deployment. See the [sanitized artifact](../spikes/f0/artifacts/bwrap-nested-namespace-x64-52705718040.json).


The latest manual native ARM64 Compose preflight [52751067818](https://github.com/vypdev/habitat/actions/runs/52751067818) passed the Darwin ARM64 host check but again found no Docker CLI, `DOCKER_HOST`, or local socket. It stopped before daemon contact, image build, Compose, or App Server startup and created no container or network. No provider authentication, inference, or HA access occurred. This keeps standalone ARM64 **BLOCKED** and is not a deployment qualification. See the [sanitized artifact](../spikes/f0/artifacts/codex-stable-0.180.0-locked-arm64-compose-startup-52751067818.json).

Native x64 alpha child run [52756017988](https://github.com/vypdev/habitat/actions/runs/52756017988) again failed `command/exec` at `namespace_setup`; MCP returned zero tools with no child or grandchild report. Both jobs reported runner `ubuntu-runner-2`; the suite-side `unshare` failure and AppArmor setting do not establish the cause. No account auth, model catalog, turn, or HA was used. The result does not qualify an Agent Worker deployment; R-SEC-02 remains **FAIL** and F0 remains **NO-GO**. See the [sanitized child artifact](../spikes/f0/artifacts/codex-alpha-bwrap-child-x64-52756017988.json) and [suite artifact](../spikes/f0/artifacts/f0-unit-suite-linux-x64-52756017988.json).

The manual-only [Windows x64 Docker preflight](../.github/workflows/f0-windows-x64-docker-preflight.yml) is in open [PR #1](https://github.com/vypdev/habitat/pull/1) and has not reached `master`; under GitHub's [manual dispatch requirement](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow), it is not dispatchable until then. It also requires the intended PC's custom `habitat-f0-windows-docker` runner label, is read-only, and refuses Docker endpoints other than the local `docker_engine` named pipe; it is not deployment or Worker qualification. A Windows x64 host with a local Linux AMD64 daemon remains **BLOCKED** until the workflow is on `master`, the intended runner is registered, and the preflight passes.
