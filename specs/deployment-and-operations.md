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

| Concern | Home Assistant OS / App | Standalone Docker / Compose |
| --- | --- | --- |
| Ui | Relative inputs, internal port, verified proxy identity | loopback + proxy TLS/autenticado o VPN |
| Persistance | /data, backups soportados/manifest | volume /data, backup CLI/admin |
| HA Core optional | proxy WS/REST internal supervisor or direct connection to dedicated user | URL WS/REST Private, TLS when remote |
| Token HA | SUPERVISOR_TOKEN of high privilege only backend, or token user dedicated | Token dedicated less privilege compatible, never agente/browser |
| Codex | ejecutable/artefacto fixed, private stdio, private auth, real sandbox checked | same binary and protocol, contenedor/proceso non-root, grants scoped |
| Home Identity | singleton /data row, reset/restore explicit | same contract with exclusive volume |
| Worker | isolated process with verified or external limits | separate worker service without geometric network |
| Internal MCP | stdio/IPC private scoped architecture | stdio/IPC private scoped architecture |
| Catalog | same volume /data, versioned assets and backups | same contract and private exports |
| Health | health/ready and diagnostics app | healthcheck Compose |
| CPU | AMD64/ARM64 initially under verification | AMD64/ARM64 initially under verification |

Packaging App with config.yaml, translations, icon/logo originals and documentation; Ingress does not require external publication of administration. Do not mount Docker socket or /config. F5 enable homeassistant_api for Core proxy and leaves connection off until authorization; no hassio_api. SUPERVISOR_TOKEN only adaptador/backend and non-inheritance in agente/compilador/parser; the proxy is from admin Core, not token observer. Verify isolation effectively, including network/IPC and token case in environment. Illustrative URL configuration is not automatic discovery; connection test and manual. Do not install any Gateway.

Standalone can be executed in lab01/Coolify for API and delegate heavy worker to dedicated private network equipment. Remote worker (postponing to F7+ yes F3 does not require it) authenticate by mTLS or rotary token and receive only Scoped Work Pack with hash/TTL, not credentials; returns artifacts signed or verified by hash. Remote Egress towards homelab also requires data policy, not simple shared SMB mount. SQLite remains in a single node; do not share WAL by network. The remote worker profile is not included in V1 without contract tests.

### Versioning and migrations

- SemView application; separate version of REST/MCP, schema_revision, compiler_version, tool_schema_version and fixed version of Codex App Server (schema/protocolo and binary).
- Supported HA Core version matrix and registration/subscription commands available according to permiso/deployment; agree compatibility after smoke of both targets. Do not install, configure or update another product.
- SQLite migrations ordered, transactional where possible; backup and preflight check; forward test from n-1 (and n-2 when supported), schema future → read-only/bloqueo explicit.
- JSON model pure and versioned migrations; preserve historical snapshots hashes and produce new migrated revision, not rewrite originals. If a previous prototype format has SceneObject with inline mesh, create definition/revision/installation by object by retaining ID when it is the same physical; dedup by hash/license confirmed, never merge by similarity or copy bindings to new instances. Historical revisions are maintained; If there was no previous release, this is design compatibility, not required migration of production.
- Derivative artifacts may invalidarse/recompilarse from validated model. Portable export with manifest and schematic. Do not promise to import all IFCs without loss.
- Releases stable/edge only if packaging and upgrade tests verify the same review. Rollback to previous image only if DB/schema compatible; otherwise restore snapshot explicitly approved. Preserve current data and explain post backup loss.
- Install App does not grant physical actions via Ui; F1–F4 No HA required, F5 native default reading connection; F7+ explicit human actions if approved. Features flags for remote AI, HA, external worker and human_actions, false by default where there is risk. No feature flag of Gateway/MCP external.

## Observability and operational UX

Structured logs with `correlation_id/job_id/step/attempt`, safe error and duration, without prompts or plans. Health of process and readiness of storage/migration; Home Assistant and Codex are optional and independent integrations, degraded status does not prevent manual editor. Added local metrics: latency, tail, retry failures, known consumption, artifacts, space, stale states, denied requests, optional GPU use. Dashboard operations, diagnostic export sanitized. Disk alerts, abnormally defeated leases and failed backups. No operating claims per exit code isolated: smoke checks result.

F0 calibrates these starting values on a proposed x86_64 or ARM64 host with 4 vCPU, 8 GiB RAM, SSD storage, and remote model inference.

| Budget | Initial target or control |
|---|---|
| PDF | 512 MiB and 1,000 pages per source, one active mutating turn per home, incremental indexing |
| Image | 25 MiB, at most 32 megapixels decoded, lazy crops and thumbnails |
| Disk | Configurable home quota, initially 5 GiB. Warn at 80% and stop writes above 95%. |
| Job | Initial local deadline of 45 minutes, three technical retries, stage or page checkpoints |
| Worker | At most two extraction processes and one compilation process subject to memory. Proposed limit of 2–4 GiB per worker, subject to F0. |
| Local API | p95 below 300 ms for metadata reads without upstream calls. Excludes streams and compilation. |
| 493-page vector PDF | Index metadata and select pages locally in under five minutes. Measure separately from OCR and model inference. |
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
| Cancellation | Stop child work and new calls. Set a terminal status after closure or lease expiry and apply retention policy. |

Domain errors include `AMBIGUOUS_VARIANT`, `CALIBRATION_MISSING`, `GEOMETRY_CONFLICT`, `SOURCE_INVALID`, `REVISION_CONFLICT`, `BUDGET_EXHAUSTED`, `AGENT_RUNTIME_UNAVAILABLE`, `HA_DENIED`, `HA_UNAVAILABLE`, `SCHEMA_UNSUPPORTED`, `ASSET_REVISION_CONFLICT`, `ASSET_IN_USE`, `ASSET_INVALID`, `PLACEMENT_PENDING`, `BINDING_REVIEW_REQUIRED`, `ARTIFACT_INTEGRITY_FAILED`, and `JOB_LEASE_LOST`. Retry transient errors only. Input and authorization errors require correction. An upstream timeout leaves credential and entity validity unresolved.

## Requirements

| ID | Phase | Required behavior | Acceptance summary |
|---|---|---|---|
| <a name="r-ops-01"></a>R-OPS-01 | F1–F3 | Support backup, restore, health, readiness, cancellation, and diagnostics. | Restore and compare digests successfully with secrets excluded by default. |

## Acceptance scenarios

| AC | Given | When | Then |
|---|---|---|---|
| <a name="ac-19"></a>AC-19 | A private PDF and an export operation | Back up or export | Exclude credentials and excluded data. Verify checksums and restore. |
| <a name="ac-24"></a>AC-24 | Clean Home Assistant App and Compose installations | Run F1 and F3 smoke checks | Demonstrate setup, login, and restart, followed by synthetic import, job execution, revision, GLB, and restore. HA remains optional. |

## Related acceptance scenarios

[AC-08](api-and-jobs.md#ac-08), [AC-20](agent-contract.md#ac-20), [AC-23](api-and-jobs.md#ac-23), [AC-28](agent-contract.md#ac-28), [AC-51](home-assistant-integration.md#ac-51), [AC-58](api-and-jobs.md#ac-58).

See the [verification strategy and traceability](../docs/verification.md#requirements-traceability).
