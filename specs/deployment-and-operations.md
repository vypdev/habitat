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

### Two deployment targets, one core

| Concern | Supervisor app on Home Assistant OS | Standalone container with Compose |
|---|---|---|
| UI | Ingress-relative routes, internal port, verified proxy identity | Loopback or an authenticated TLS proxy; private access may use a VPN |
| Persistence | Private `/data` with supported backup and artifact manifest | Exclusive `/data` volume with authorized backup and restore |
| Optional Home Assistant | Supervisor Core WebSocket and REST proxy, or a supported direct connection | Explicitly configured native WebSocket and REST endpoints; TLS for remote access |
| Home Assistant credentials | Privileged Core proxy credential, or a dedicated credential if supported | Dedicated credential with the least privileges that satisfy the verified read commands |
| Codex | Pinned executable and protocol, private stdio and auth storage, qualified isolation | Same pinned runtime contract, non-root process, scoped grants, and independently qualified isolation |
| Home identity | One persisted home; explicit reset or restore | Same contract with an exclusive volume |
| Workers | Isolated processing with verified resource and access limits | Isolated geometry worker with no network access |
| Internal MCP | Private, authenticated architectural broker | Same contract with scoped IPC |
| Catalog | Local versioned assets, backups, and private exports | Same catalog and portability contract |
| Health | Process health, storage readiness, and sanitized diagnostics | Compose health checks with the same application semantics |
| CPU | AMD64 and ARM64 qualification pending | AMD64 and ARM64 qualification pending |

The proposed Supervisor package uses Ingress, its own artwork, and
deployment documentation. Administration does not require exposure to
the public internet. The package MUST NOT mount the Docker socket or
Home Assistant's `/config`. If F5 uses the Core proxy and the selected
Supervisor version supports it, request only `homeassistant_api` for
that connection. Keep the optional connection off until authorized.
`SUPERVISOR_TOKEN` grants Core administrator access through the proxy.
Keep it in the trusted adapter and exclude it from the agent and workers.

**F0 Supervisor topology finding.** Current Home Assistant app documentation
defines an app as one Supervisor-managed container. S6 overlay may supervise
multiple programs in that container, while the Supervisor connects all app
containers to a shared internal network with Core, Supervisor, and other apps.
Inter-app ports are reachable without a separate permission. The app manifest
does not expose a per-process network or IPC namespace setting. Separate UIDs
and private file permissions inside one app therefore do not establish the
required network or IPC isolation. Separate Supervisor apps would have
separate containers and private `/data`, but still share that network and
independently managed lifecycles. No Habitat topology has demonstrated the
required denials. Maintainers must choose and approve a package topology, or
keep the embedded agent unavailable on HAOS; the choice itself does not pass
F0. See the [F0 contract review](../docs/f0-validation.md#supervisor-app-topology-constraint-official-contract-review-2026-12-26)
and [ADR-018](../docs/adr/018-app-server-transport-and-isolation.md).

Before enabling the embedded agent on either target, run the blocking
[F0 isolation gate](security-and-privacy.md#f0-isolation-gate). Verify the
actual environment, filesystem, process, network, IPC, and broker
boundaries with synthetic fixtures. If a target cannot enforce them,
keep the agent disabled there and retain manual modeling. Repeat the
credential and adapter isolation check with the approved F5 connection.
The F0 and F5 checks have not run. F1–F6 MUST NOT perform Home Assistant
writes.

A remote worker is a deferred F7+ deployment option. It would require an
approved trust and data policy, authenticated scoped work packages with
digests and expiration, and verified output artifacts. It would receive
no Home Assistant or inference credentials. Keep the initial database on
one node and do not place SQLite WAL on a shared network filesystem.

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

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-19"></a>AC-19 | A synthetic sensitive PDF and a proposed backup or export | Back up or export | Exclude credentials and data disallowed by the selected export policy. Verify manifest checksums and test an authorized restore. |
| <a name="ac-24"></a>AC-24 | Clean Home Assistant App and Compose installations | Run F1 and F3 smoke checks | Demonstrate setup, login, and restart, followed by synthetic import, job execution, revision, GLB, and restore. HA remains optional. |

## Related acceptance scenarios

[AC-08](api-and-jobs.md#ac-08), [AC-20](agent-contract.md#ac-20), [AC-23](api-and-jobs.md#ac-23), [AC-28](agent-contract.md#ac-28), [AC-51](home-assistant-integration.md#ac-51), [AC-58](api-and-jobs.md#ac-58).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
